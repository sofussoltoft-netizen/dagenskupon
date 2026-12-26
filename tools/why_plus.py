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


def improve(rows, M):
    by = {('%s – %s' % (m['h'], m['a'])): m for m in M.values()}
    n = 0
    for x in rows:
        m = by.get(x.get('match'))
        if not m or not x.get('sel') or x.get('prob') is None: continue
        pr = x['prob'] / 100   # picks og linjer har chancen i %
        sh, sa, H, A = m['h'], m['a'], m['H'], m['A']
        w = x.get('why') or ''
        if ' Kort sagt: ' in w: continue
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
