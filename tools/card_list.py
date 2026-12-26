"""Dagens 5 spillere med størst chance for et kort (Frederik 26/12 09:56: "vi skal tilføje den gamle liste med gulekort.
Bare hvilke 5 spillere er mest tilbøjelige til at få kort i dag").

Kilde: bet365's "Spiller - Kort"-tabel fra Byg væddemål (b1.json: PK = [navn, seneste 5 (1 = kort), odds]).
Chancen er bet365's pris uden ca. 12 % avance (som de andre ensidede spillerspil). Den gamle liste (17-20/12) brugte vores egen
model og ramte kun 6 af 40 (15 %) mod 26 % lovet; de 9 af dem med bet365-odds ramte 2 mod 2,6 ventet. Derfor kun bet365's pris.
Kun spillere med mindst 3 af de seneste 5 kampe hos bet365, og ingen skadede eller tvivlsomme (kd-listerne).

top(B, kdrows, date, league, n=5) -> poster til data/cards.json (samme felter som før).

Fra 26/12 13:31 (Frederik: "Når du kigger på gule kort og hvilke spillere skal du også kigge på alle spillerens sidste 100
kampe og se om du kan danne mønstre"): med model=tools.card_model.CardModel(...) bremses chancen af spillerens egne
ligakampe: chance = min(bet365 uden 12 % margin, kortmodellen). Kun spillere, modellen kender (mindst 10 ligakampe i data
og start i mindst 3 af de seneste 5), kommer med, og holdet tages fra hans seneste kamp. Testet på 2026: modellens top 5
pr. kampdag ramte 26,5 % (sagt 26,1 %); bet365's kortpriser for sandsynlige startere summerede 26/12 til ca. 1,5 gange det,
historikken siger. Flere ligaer: merge() tager de n bedste på tværs og nummererer id'erne.
"""
import re, unicodedata

MARGIN1 = 1.12
f1 = lambda x: ('%.1f' % x).replace('.', ',')
f2 = lambda x: ('%.2f' % x).replace('.', ',')
od = lambda x: ('%.2f' % x).rstrip('0').rstrip('.').replace('.', ',')


def _norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z ]', '', s).strip()


def _out(name, lst):
    """lst = ['J. Gomes', 'W. Isidor (tvivl)']; sammenligner efternavn (og forbogstav, hvis det findes)."""
    nn = _norm(name).split()
    if not nn: return False
    for x in lst:
        x = re.sub(r'\s*\(.*?\)\s*$', '', x)
        xx = _norm(x).split()
        if not xx: continue
        if xx[-1] == nn[-1] and (len(xx) == 1 or len(xx[0]) > 1 or xx[0][0] == nn[0][0]): return True
    return False


def top(B, kdrows, date, league, n=5, teams=None, model=None, skip=()):
    """B = {hjemmehold (bet365): b1-dict med teams og PK}; kdrows = {hjemmehold: dict(t, h, a, ref, mh, ma, H, A)};
    teams = {spillernavn: hold} (fx fra FPL bootstrap-static), da bet365's tabel blander begge hold."""
    cand = []
    for hs, b in B.items():
        k = kdrows.get(hs)
        if not k or hs in skip: continue
        h, a = b['teams']
        for nm, l5, odds in b.get('PK') or []:
            if not odds or len(l5 or '') < 3: continue
            cand.append(dict(hs=hs, h=h, a=a, k=k, b=b, nm=nm, l5=l5, odds=float(odds)))
    out = []
    if model:
        for c in cand:
            c['mp'] = model.predict(c['nm'], c['h'], c['a'], c['b'].get('R'), date)
            c['p'] = min(1 / (c['odds'] * MARGIN1), c['mp']['prob']) if c['mp'] else 0
        cand = [c for c in cand if c['mp'] and c['mp']['n'] >= 10 and c['mp']['st5'] >= 3]
        cand.sort(key=lambda c: (-c['p'], c['odds']))
    else:
        cand.sort(key=lambda c: (c['odds'], -c['l5'].count('1'), -len(c['l5'])))
    for c in cand:
        k = c['k']
        if _out(c['nm'], k['mh'] + k['ma']): continue
        team = (teams or {}).get(c['nm'])
        pr = 1 / (c['odds'] * MARGIN1)
        mp = c.get('mp')
        if mp: team = mp['team']; pb = pr; pr = c['p']
        g, kk = len(c['l5']), c['l5'].count('1')
        ref = k.get('ref')
        why = ('bet365 giver %s for, at %s får et kort i %s. Uden bookmakerens margin svarer det til ca. %d %%. Han har fået kort i %d af sine seneste %d kampe hos bet365 (%s).'
               % (od(c['odds']), c['nm'], c['h'] + ' – ' + c['a'], round((pb if mp else pr) * 100), kk, g, c['l5']))
        if mp:
            why += (' I sine seneste %d ligakampe (Premier League og Championship siden august 2024) har han fået kort i %d og begået %s frispark pr. 90 minutter, og han har startet %d af de seneste 5.'
                    % (mp['n100'], mp['K100'], f1(mp['f90']), mp['st5']))
            if mp['seaY'] in (4, 9): why += ' Han står på %d gule i sæsonen, ét fra karantæne, og spillere i den situation har fået lidt færre kort.' % mp['seaY']
            why += (' Vores kortmodel (2.298 kampe: hans egne kort og frispark, hjemme/ude, favorit eller ej og modstanderens stil) siger %d %%.' % round(mp['prob'] * 100))
        why += ' %s får %s gule pr. kamp (seneste 5: %s), %s får %s (seneste 5: %s).' % (c['h'], f2(k['H']['yc']), f1(k['H']['yc5']), c['a'], f2(k['A']['yc']), f1(k['A']['yc5']))
        if ref: why += ' Dommer %s giver %s gule pr. kamp i %d kampe.' % (ref[0], f2(ref[2]), ref[1])
        why += (' Vi bruger den laveste af de to (%d %%), fordi bet365\'s kortpriser tit lover mere, end spillernes historik siger.' % round(pr * 100) if mp else
                ' Chancen er bet365\'s pris uden margin: vores egen kortmodel ramte for sjældent (6 af 40 i december).')
        out.append(dict(date=date, time=k['t'], league=league, match=c['h'] + ' – ' + c['a'], player=c['nm'], team=team or '',
                        l5=c['l5'], odds=c['odds'], prob=round(pr * 100, 1), ref=ref[0] if ref else '', why=why, status='open'))
        if len(out) >= n: break
    for i, e in enumerate(out): e['id'] = 'y%s%02d' % (date.replace('-', ''), i + 1)
    return out


def merge(lists, date, n=5):
    """lists = resultater af top(..., n=50) for hver liga -> de n bedste på tværs med nye id'er."""
    out = sorted([e for l in lists for e in l], key=lambda e: (-e['prob'], e['odds']))[:n]
    for i, e in enumerate(out): e['id'] = 'y%s%02d' % (date.replace('-', ''), i + 1)
    return out
