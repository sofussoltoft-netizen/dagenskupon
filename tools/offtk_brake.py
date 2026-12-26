"""Bremse (kun nedad) på holdspil og kampspil om offside og tacklinger. Bygget 26/12 efter tabene i Aston Villa - Leeds.

Hvorfor: Holdspillene på offside og tacklinger bruger bet365's pris uden margin, fordi vi ikke havde afgjorte spil at teste på.
Den 26/12 tabte "Over 3,5 offside i kampen" (78 %), "Over 4,5" (64 %) og "Leeds over 2,5 offside" (73 %), da kampen kun fik 3
offside (FotMob/Opta viser det samme som ESPN: 1 og 2). bet365's stige lå dén dag 0,2-0,9 offside over det, holdenes egne tal siger.

Test (ESPN, Premier League + Championship 2024-27, 1.757 kampe med holdstatistik, kun kampe før hver kamp i samme sæson, mindst 6):
- Forventet antal for holdet = (holdets eget snit + modstanderens snit imod) / 2. Den simple model rammer niveauet
  (hældning 1,05-1,10). Den ganger-model, der regner holdets snit x modstanderens / ligasnit, skyder for højt i begge ender
  (hældning kun 0,57-0,68), og det er den, bet365's stiger ligner.
- Spredning: offside er næsten Poisson (varians/snit 1,09-1,10), tacklinger spredes mere (hold 1,42, kamp 1,59), så vi bruger en
  negativ binomial med de tal.
- I zonen 60-92 % rammer modellen inden for 1-3 point (overs 1-3 point for høje, unders 0-3 point for lave), på 1.400 kampe
  og 2.800 holdkampe. Den er altså ikke for optimistisk på unders, og vi bruger den kun som loft (min).

Regel: prob = min(bet365 uden margin, modellen). Hæver aldrig. Kun åbne spil. Spillere (N+ tacklinger) røres ikke (props_emp).

Brug: python3 tools/offtk_brake.py <espn_teamstats.txt> <dato> [--write]
Holdstatistikken hentes med tools/espn_team_stats.js i en espn.com-fane.
"""
import json, math, re, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settle_fb import AL, nz

LG = {'Premier League': 'eng.1', 'Championship': 'eng.2'}
DISP = {('off', 'team'): 1.10, ('off', 'kamp'): 1.09, ('tk', 'team'): 1.42, ('tk', 'kamp'): 1.59}
MIN_N = 6
RX_M = re.compile(r'^(Over|Under) (\d+),5 (offside|tacklinger) i kampen$')
RX_T = re.compile(r'^(.+) (over|under) (\d+),5 (offside|tacklinger)$')
TAG = 'ESPN-tal for holdene'


def dk(x, n=1):
    return f"{x:.{n}f}".replace('.', ',')


def gange(p):
    n = round(p * 10)
    return 'cirka %d af 10 gange' % n if 1 <= n <= 9 else ('næsten hver gang' if n >= 10 else 'sjældent')


def season_start(date):
    y, m = int(date[:4]), int(date[5:7])
    return '%d-07-01' % (y if m >= 7 else y - 1)


def load(path, date):
    """Snit pr. hold (for og imod) i indeværende sæson, kun kampe før datoen."""
    s0 = season_start(date)
    S = collections.defaultdict(lambda: collections.defaultdict(list))
    seen = set()
    for l in open(path, encoding='utf-8'):
        f = l.rstrip('\n').split('|')
        if len(f) < 19 or not (s0 <= f[1] < date) or f[0] in seen:
            continue
        seen.add(f[0])
        h = [f[3]] + [float(x) for x in f[4:11]]
        a = [f[11]] + [float(x) for x in f[12:19]]
        if h[2] == 0 and a[2] == 0:
            continue
        for idx, name in ((1, 'off'), (2, 'tk')):
            for me, op in ((h, a), (a, h)):
                S[(f[2], key(me[0]), name)]['for'].append(me[idx])
                S[(f[2], key(op[0]), name)]['ag'].append(me[idx])
    return S


def key(team):
    t = nz(team)
    return AL.get(t, t)


def nb_sf(k, m, v):
    """P(X > k) for en negativ binomial med snit m og varians v (Poisson hvis v <= m)."""
    if v <= m * 1.0001:
        s, t = 0.0, math.exp(-m)
        for i in range(k + 1):
            s += t
            t *= m / (i + 1)
        return 1 - s
    p = m / v
    r = m * m / (v - m)
    s, t = 0.0, p ** r
    for i in range(k + 1):
        s += t
        t *= (i + r) / (i + 1) * (1 - p)
    return 1 - s


def mu(S, lg, team, opp, name):
    F = S.get((lg, key(team), name), {}).get('for', [])
    A = S.get((lg, key(opp), name), {}).get('ag', [])
    if len(F) < MIN_N or len(A) < MIN_N:
        return None
    return (sum(F) / len(F) + sum(A) / len(A)) / 2


def model(S, p):
    lg = LG.get(p.get('league'))
    if not lg or ' – ' not in p['match']:
        return None
    h, a = p['match'].split(' – ', 1)
    m = RX_M.match(p['sel'])
    if m:
        ou, k, st = m.group(1).lower(), int(m.group(2)), m.group(3)
        name = 'off' if st == 'offside' else 'tk'
        m1, m2 = mu(S, lg, h, a, name), mu(S, lg, a, h, name)
        if m1 is None or m2 is None:
            return None
        M, lev, who = m1 + m2, 'kamp', 'i kampen'
    else:
        m = RX_T.match(p['sel'])
        if not m:
            return None
        t, ou, k, st = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        if t not in (h, a):
            return None
        name = 'off' if st == 'offside' else 'tk'
        M = mu(S, lg, t, a if t == h else h, name)
        if M is None:
            return None
        lev, who = 'team', 'for ' + t
    po = nb_sf(k, M, DISP[(name, lev)] * M)
    pr = po if ou == 'over' else 1 - po
    return 100 * pr, M, who, 'offside' if name == 'off' else 'tacklinger'


def apply(S, rows, is_line=False):
    n = 0
    for p in rows:
        if p.get('status', 'open') != 'open' or p.get('bot') not in ('offside', 'tackle'):
            continue
        r = model(S, p)
        if not r:
            continue
        pm, M, who, st = r
        pm = round(pm, 1)
        if pm >= p['prob'] - 0.5 or TAG in (p.get('why') or ''):
            continue
        old = p['prob']
        txt = (f"{TAG} i denne sæson giver ca. {dk(M)} {st} {who} og {dk(pm)} % for spillet, mens bet365 siger {dk(old)} %. "
               f"Vi bruger det laveste. Den beregning ramte inden for 1-3 point på 1.757 kampe fra Premier League og Championship 2024-27.")
        w = p.get('why') or ''
        mk = re.search(r' Kort sagt: (.*?)(cirka \d+ af 10 gange|næsten hver gang|sjældent) \((\d+) %\)\.$', w)
        if mk:
            w = w[:mk.start()] + ' ' + txt + ' Kort sagt: ' + mk.group(1) + '%s (%d %%).' % (gange(pm / 100), round(pm))
        else:
            w = (w + ' ' + txt).strip()
        p['why'] = w
        p['prob'] = pm
        p['offtkFrom'] = old
        if p.get('pick'):
            p['pick'] = False
        if p.get('value') and pm * p['odds'] / 100 < 1.0:
            p['value'] = False
        n += 1
    return n


def main():
    path, date = sys.argv[1], sys.argv[2]
    write = '--write' in sys.argv
    S = load(path, date)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pp = os.path.join(root, 'data', 'picks.json')
    lp = os.path.join(root, 'data', 'lines', date + '.json')
    d = json.load(open(pp, encoding='utf-8'))
    P = d if isinstance(d, list) else d['picks']
    today = [p for p in P if p.get('date') == date and ' @ ' not in p['match']]
    n1 = apply(S, today)
    n2 = 0
    if os.path.exists(lp):
        L = json.load(open(lp, encoding='utf-8'))
        LL = L if isinstance(L, list) else L.get('lines', [])
        n2 = apply(S, LL, True)
    print(f'bremset {n1} spil og {n2} linjer')
    if write:
        json.dump(d, open(pp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        if os.path.exists(lp):
            json.dump(L, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
