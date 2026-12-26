"""Bedre "Hvorfor?"-tekster på fodboldlinjer (Frederik 26/12 09:56: "Fx her synes jeg der mangler lidt forklaring",
om Lucky Lotte-spillet Over 10,5 skud på mål i kampen, hvis tekst kun var holdenes gennemsnit og bet365's chance).

Ændrer kun tekst, aldrig chancer eller odds.
- Holdlinjer (offside, tacklinger, skud på mål): skrives om med seneste 5, forventet antal og en kort konklusion.
- Hjørnespark og kort: får en kort konklusion til sidst ("Kort sagt: ... kræver N eller flere, vi forventer ca. X ...").

improve(rows, M): rows = picks/linjer (dict med match, bot, sel, prob, why); M = {hjemmehold: dict(h, a, H, A)} som i
byggeskabelonen (H/A = holdtal efter TK-listen).
"""
import math, re

f1 = lambda x: ('%.1f' % x).replace('.', ',')
num = lambda s: float(s.replace(',', '.'))

UNITS = {'offside': ('of', 'ofa', 'of5', 'ofa5'), 'tacklinger': ('tk', 'tka', 'tk5', 'tka5'), 'skud på mål': ('sot', 'sota', None, None)}
NOHIST = {'offside': 'offside', 'tacklinger': 'tacklinger', 'skud på mål': 'skud på mål'}
RX_TEAM = re.compile(r'^(?:(?P<tn>.+?) )?(?P<ou>[Oo]ver|[Uu]nder) (?P<L>\d+(?:,\d+)?) (?P<unit>offside|tacklinger|skud på mål)(?P<k> i kampen)?$')
RX_CNT = re.compile(r'^(?:(?P<tn>.+?) )?(?P<ou>[Oo]ver|[Uu]nder) (?P<L>\d+(?:,\d+)?) (?P<unit>hjørnespark|kort)(?P<k> i kampen)?$')


def gange(pr):
    n = int(round(pr * 10))
    return 'næsten altid' if n >= 10 else 'næsten aldrig' if n <= 0 else 'cirka %d af 10 gange' % n


def konklusion(ou, L, unit, E, pr, who):
    """who = 'i kampen' eller holdnavn. E = forventet antal."""
    over = ou.lower() == 'over'
    n = int(math.floor(L)) + 1 if over else int(math.floor(L))
    ting = unit
    if over:
        krav = '%s kræver %d eller flere %s%s' % ('Over ' + f1(L), n, ting, '' if who == 'i kampen' else ' til ' + who)
        d = n - E
        if d >= 0.5: tekst = 'Vi forventer ca. %s, så der skal %s flere til end normalt' % (f1(E), f1(d))
        elif d <= -0.5: tekst = 'Vi forventer ca. %s, altså %s mere end der skal til' % (f1(E), f1(-d))
        else: tekst = 'Vi forventer ca. %s, altså lige omkring grænsen' % f1(E)
    else:
        krav = '%s kræver højst %d %s%s' % ('Under ' + f1(L), n, ting, '' if who == 'i kampen' else ' til ' + who)
        d = E - n
        if d >= 0.5: tekst = 'Vi forventer ca. %s, så der skal %s færre til end normalt' % (f1(E), f1(d))
        elif d <= -0.5: tekst = 'Vi forventer ca. %s, altså %s under grænsen' % (f1(E), f1(-d))
        else: tekst = 'Vi forventer ca. %s, altså lige omkring grænsen' % f1(E)
    return ' Kort sagt: %s. %s, og det sker %s (%d %%).' % (krav, tekst, gange(pr), round(pr * 100))


def resultat(x, m, R, pr):
    """Resultat og dobbeltchance (Frederik 26/12 10:18: "Forstår hellere ikke helt noget som det her. Kigger den på alt",
    om Uafgjort eller Leeds): hvad spillet betyder, alle tre udfald fra bet365, at prisen regner begge hold med, og en konklusion."""
    sh, sa, H, A = m['h'], m['a'], m['H'], m['A']
    if not R or len(R) < 3 or not all(R): return None
    iv = [1 / o for o in R]; s = sum(iv); ph, pd, pa = [v / s for v in iv]
    sel, w = x['sel'], x.get('why') or ''
    i = w.find(sh + ' har ')
    tail = (' ' + w[i:]) if i >= 0 else ''
    tail = re.sub(r'\b1 sejre\b', '1 sejr', re.sub(r'\b1 uafgjorte\b', '1 uafgjort', tail))
    if tail: tail = ' Form: V = sejr, U = uafgjort, T = nederlag.' + tail
    if sel == sh + ' vinder': mean, ks, p0 = 'Du vinder kun, hvis %s vinder. Uafgjort og %s-sejr taber.' % (sh, sa), '%s skal vinde hjemme mod %s' % (sh, sa), ph
    elif sel == sa + ' vinder': mean, ks, p0 = 'Du vinder kun, hvis %s vinder. Uafgjort og %s-sejr taber.' % (sa, sh), '%s skal vinde ude mod %s' % (sa, sh), pa
    elif sel == 'Uafgjort': mean, ks, p0 = 'Du vinder kun, hvis kampen ender uafgjort.', 'kampen skal ende uafgjort', pd
    elif sel == sh + ' eller uafgjort': mean, ks, p0 = 'Du vinder, hvis %s vinder eller kampen ender uafgjort. Du taber kun, hvis %s vinder.' % (sh, sa), '%s må ikke tabe hjemme til %s' % (sh, sa), ph + pd
    elif sel == 'Uafgjort eller ' + sa: mean, ks, p0 = 'Du vinder, hvis %s vinder eller kampen ender uafgjort. Du taber kun, hvis %s vinder.' % (sa, sh), '%s må ikke tabe ude mod %s' % (sa, sh), pa + pd
    elif sel == '%s eller %s' % (sh, sa): mean, ks, p0 = 'Du vinder, hvis et af holdene vinder. Du taber kun ved uafgjort.', 'kampen må ikke ende uafgjort', ph + pa
    else: return None
    t = mean + ' bet365\'s kampodds uden margin giver %s %d %%, uafgjort %d %% og %s %d %%, så spillet har %d %%.' % (sh, round(ph * 100), round(pd * 100), sa, round(pa * 100), round(p0 * 100))
    if abs(pr - p0) >= 0.005:
        t += ' Favoritter i Premier League har i 581 kampe (2021-26) vundet lidt oftere end prisen siger, så chancen er sat til %d %%.' % round(pr * 100)
    t += ' Vi bruger bet365\'s pris, fordi den allerede regner begge hold med (styrke, hjemmebane, form og skader), og ingen model har slået den på 13.604 kampe.'
    if H.get('hgf') is not None and A.get('agf') is not None:
        t += ' %s scorer %s og lukker %s ind pr. ligakamp hjemme, %s scorer %s og lukker %s ind ude.' % (sh, f1(H['hgf']), f1(H['hga']), sa, f1(A['agf']), f1(A['aga']))
    return t + tail + ' Kort sagt: %s. Det sker %s (%d %%).' % (ks[0].upper() + ks[1:], gange(pr), round(pr * 100))


def improve(rows, M, R=None):
    """R = {kamp: [hjemme, uafgjort, ude]} (bet365's 1X2-odds) til resultat- og dobbeltchance-tekster."""
    by = {('%s – %s' % (m['h'], m['a'])): m for m in M.values()}
    n = 0
    for x in rows:
        m = by.get(x.get('match'))
        if not m or not x.get('sel') or x.get('prob') is None: continue
        pr = x['prob'] / 100   # picks og linjer har chancen i %
        sh, sa, H, A = m['h'], m['a'], m['H'], m['A']
        w = x.get('why') or ''
        if ' Kort sagt: ' in w: continue
        if x.get('bot') == 'resultat':
            t = resultat(x, m, (R or {}).get(x['match']), pr)
            if t: x['why'] = t; n += 1
            continue
        t = RX_TEAM.match(x['sel'])
        if t and x.get('bot') in ('offside', 'tackle', 'skud'):
            unit = t['unit']; a, b, a5, b5 = UNITS[unit]
            if H.get(a) is None or A.get(a) is None: continue
            Eh, Ea = (H[a] + A[b]) / 2, (A[a] + H[b]) / 2
            s5 = lambda T, O: (' (seneste 5: %s / %s)' % (f1(T[a5]), f1(T[b5]))) if a5 and T.get(a5) is not None and T.get(b5) is not None else ''
            tn = t['tn']
            base = '%s laver %s og giver %s %s pr. ligakamp%s, %s laver %s og giver %s%s.' % (sh, f1(H[a]), f1(H[b]), unit, s5(H, A), sa, f1(A[a]), f1(A[b]), s5(A, H))
            if tn:
                E = Eh if tn == sh else Ea if tn == sa else None
                if E is None: continue
                base += ' Ud fra det forventer vi, at %s laver ca. %s.' % (tn, f1(E))
            else:
                E = Eh + Ea
                base += ' Ud fra det forventer vi ca. %s i kampen (%s ca. %s, %s ca. %s).' % (f1(E), sh, f1(Eh), sa, f1(Ea))
            base += ' bet365 uden margin: %d %%. Vi har endnu ingen afgjorte holdspil på %s, så chancen er bet365\'s pris og ikke vores egen.' % (round(pr * 100), NOHIST[unit])
            x['why'] = base + konklusion(t['ou'], num(t['L']), unit, E, pr, tn or 'i kampen'); n += 1
            continue
        c = RX_CNT.match(x['sel'])
        if c and x.get('bot') in ('hjorne', 'kort'):
            mm = re.search(r'forventer (\d+,\d+)-(\d+,\d+) (?:hjørnespark|kort)', w)
            if not mm: continue
            eh, ea = num(mm.group(1)), num(mm.group(2))
            tn = c['tn']
            E = eh + ea if not tn else eh if tn == sh else ea if tn == sa else None
            if E is None: continue
            x['why'] = w.rstrip() + konklusion(c['ou'], num(c['L']), c['unit'], E, pr, tn or 'i kampen'); n += 1
    return n


def load_kd(path, SH, TK):
    """kd.txt-rækker -> M som i byggeskabelonen (kun det improve() bruger)."""
    def nm(v):
        try: return float(v)
        except Exception: return None
    M = {}
    for line in open(path):
        a = line.rstrip('\n').split('~')
        if len(a) < 13: continue
        h, aw, th, ta = a[3], a[4], a[9], a[10]
        M[SH[h]] = dict(h=SH[h], a=SH[aw], H=dict(zip(TK, [nm(v) for v in th.split(',')])), A=dict(zip(TK, [nm(v) for v in ta.split(',')])))
    return M
