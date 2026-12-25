"""Afregn åbne NBA-spil i data/picks.json ud fra Sofascore-tal (22/12).
1) python3 -I tools/nba/settle.py --query data/picks.json      -> skriver linjen 'window.KQ=...;' til sofascore_box.js
2) kør 'window.KQ=...;' + tools/nba/sofascore_box.js i en Sofascore-fane, gem localStorage.kkBox som box.txt (én linje pr. post)
3) python3 -I tools/nba/settle.py data/picks.json box.txt       -> sætter status won/lost/void og 'actual'
   Linjefilerne til Lucky Lotte (data/lines/nba-<dato>.json) tages med ved at nævne dem efter picks.json i både 1) og 3).
Spillerspil er void, hvis spilleren ikke var på banen (bet365's regel). Kamplinjer tæller forlænget spilletid med.
"""
import sys, json, re, time, unicodedata

STAT = {'Point': ['points'], 'Rebounds': ['rebounds'], 'Assists': ['assists'], '3-point scoret': ['threes'], 'Steals': ['steals'], 'Blocks': ['blocks'],
        'Point, assists & rebounds': ['points', 'rebounds', 'assists'], 'Point & rebounds': ['points', 'rebounds'],
        'Point & assists': ['points', 'assists'], 'Rebounds & assists': ['rebounds', 'assists'],
        'Assists & rebounds': ['assists', 'rebounds'], 'Steals & blocks': ['steals', 'blocks']}
COLS = ['sec', 'points', 'rebounds', 'assists', 'threes', 'steals', 'blocks']


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[^a-z ]", '', s.replace('-', ' '))
    return ' '.join(w for w in s.split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv'))


def due(p, now):
    return p.get('league') == 'NBA' and p.get('status') == 'open' and p.get('ts', 0) < now - 3.5 * 3600e3


def player_of(p):
    m = re.match(r'^(.*?)\s+(\d+)\+', p['sel'])
    return (m.group(1), int(m.group(2))) if m and p['mkt'] in STAT else (None, None)


def query(*paths):
    P = [x for path in paths for x in json.load(open(path))]; now = time.time() * 1000; q = {}
    for p in P:
        if not due(p, now): continue
        a, h = p['match'].split(' @ ')
        g = q.setdefault((p['date'], a, h), set())
        nm, _ = player_of(p)
        if nm: g.add(nm)
    return 'window.KQ=' + json.dumps([[d, a, h, sorted(n)] for (d, a, h), n in sorted(q.items())], ensure_ascii=False) + ';'


def settle(path, box):
    P = json.load(open(path)); now = time.time() * 1000
    G, PL = {}, {}
    for line in open(box):
        f = line.strip().split('|')
        if f[0] == 'G': G[(f[1], f[2], f[3])] = f[4:]
        elif f[0] == 'P': PL[(f[1], f[2], f[3], norm(f[4]))] = dict(zip(COLS, map(float, f[5:12])))
    n = {'won': 0, 'lost': 0, 'void': 0}
    for p in P:
        if not due(p, now): continue
        a, h = p['match'].split(' @ ')
        g = G.get((p['date'], a, h))
        if not g or g[0] != 'finished': continue
        sa, sh = float(g[1]), float(g[2])
        nm, k = player_of(p)
        if nm:
            r = PL.get((p['date'], a, h, norm(nm)))
            if not r or r['sec'] <= 0: p['status'] = 'void'; p['actual'] = 'spillede ikke'
            else:
                v = sum(r[s] for s in STAT[p['mkt']]); p['actual'] = int(v); p['status'] = 'won' if v >= k else 'lost'
        elif p['bot'] == 'vinder':
            team = p['sel'].replace(' vinder', ''); won = (sa > sh) if team == a else (sh > sa)
            p['status'] = 'won' if won else 'lost'; p['actual'] = f'{a} {sa:.0f}-{sh:.0f} {h}'
        elif p['bot'] == 'total':
            ou, line_ = re.match(r'^(Over|Under) ([\d.]+)', p['sel']).groups(); tot = sa + sh
            p['status'] = 'won' if (tot > float(line_)) == (ou == 'Over') else 'lost'; p['actual'] = int(tot)
        elif p['bot'] == 'handicap':
            team, hc = re.match(r'^(.*) ([+-][\d.]+)$', p['sel']).groups(); mg = (sa - sh) if team == a else (sh - sa)
            v = mg + float(hc); p['status'] = 'won' if v > 0 else 'lost' if v < 0 else 'void'; p['actual'] = f'{a} {sa:.0f}-{sh:.0f} {h}'
        else: continue
        n[p['status']] += 1
    json.dump(P, open(path, 'w'), ensure_ascii=False, indent=0)
    print('afregnet:', n)


if __name__ == '__main__':
    # flere filer: settle.py --query data/picks.json data/lines/nba-<dato>.json ... og settle.py data/picks.json [linjefiler ...] box.txt
    if sys.argv[1] == '--query': print(query(*sys.argv[2:]))
    else:
        for f in sys.argv[1:-1]: settle(f, sys.argv[-1])
