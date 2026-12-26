"""Dagens 5 spillere med størst chance for et kort (Frederik 26/12 09:56: "vi skal tilføje den gamle liste med gulekort.
Bare hvilke 5 spillere er mest tilbøjelige til at få kort i dag").

Kilde: bet365's "Spiller - Kort"-tabel fra Byg væddemål (b1.json: PK = [navn, seneste 5 (1 = kort), odds]).
Chancen er bet365's pris uden ca. 12 % avance (som de andre ensidede spillerspil). Den gamle liste (17-20/12) brugte vores egen
model og ramte kun 6 af 40 (15 %) mod 26 % lovet; de 9 af dem med bet365-odds ramte 2 mod 2,6 ventet. Derfor kun bet365's pris.
Kun spillere med mindst 3 af de seneste 5 kampe hos bet365, og ingen skadede eller tvivlsomme (kd-listerne).

top(B, kdrows, date, league, n=5) -> poster til data/cards.json (samme felter som før).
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


def top(B, kdrows, date, league, n=5, teams=None):
    """B = {hjemmehold (bet365): b1-dict med teams og PK}; kdrows = {hjemmehold: dict(t, h, a, ref, mh, ma, H, A)};
    teams = {spillernavn: hold} (fx fra FPL bootstrap-static), da bet365's tabel blander begge hold."""
    cand = []
    for hs, b in B.items():
        k = kdrows.get(hs)
        if not k: continue
        h, a = b['teams']
        for nm, l5, odds in b.get('PK') or []:
            if not odds or len(l5 or '') < 3: continue
            cand.append(dict(hs=hs, h=h, a=a, k=k, nm=nm, l5=l5, odds=float(odds)))
    out = []
    for c in sorted(cand, key=lambda c: (c['odds'], -c['l5'].count('1'), -len(c['l5']))):
        k = c['k']
        if _out(c['nm'], k['mh'] + k['ma']): continue
        team = (teams or {}).get(c['nm'])
        pr = 1 / (c['odds'] * MARGIN1)
        g, kk = len(c['l5']), c['l5'].count('1')
        ref = k.get('ref')
        why = ('bet365 giver %s for, at %s får et kort i %s. Uden bookmakerens margin svarer det til ca. %d %%. Han har fået kort i %d af sine seneste %d kampe hos bet365 (%s).'
               % (od(c['odds']), c['nm'], c['h'] + ' – ' + c['a'], round(pr * 100), kk, g, c['l5']))
        why += ' %s får %s gule pr. kamp (seneste 5: %s), %s får %s (seneste 5: %s).' % (c['h'], f2(k['H']['yc']), f1(k['H']['yc5']), c['a'], f2(k['A']['yc']), f1(k['A']['yc5']))
        if ref: why += ' Dommer %s giver %s gule pr. kamp i %d kampe.' % (ref[0], f2(ref[2]), ref[1])
        why += ' Chancen er bet365\'s pris uden margin: vores egen kortmodel ramte for sjældent (6 af 40 i december).'
        out.append(dict(date=date, time=k['t'], league=league, match=c['h'] + ' – ' + c['a'], player=c['nm'], team=team or '',
                        l5=c['l5'], odds=c['odds'], prob=round(pr * 100, 1), ref=ref[0] if ref else '', why=why, status='open'))
        if len(out) >= n: break
    for i, e in enumerate(out): e['id'] = 'y%s%02d' % (date.replace('-', ''), i + 1)
    return out
