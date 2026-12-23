"""Genopbyg en bet365-fil ud fra den gamle fil og kkdiff-output (stdin). Brug: python3 -I tools/nba/rowpatch.py gammel.txt ny.txt < diff.txt"""
import sys
old, out = sys.argv[1], sys.argv[2]
o = open(old, encoding='utf-8').read()
O = []
for g in filter(None, o.split('#')):
    i = g.index('~'); j = g.index('~', i + 1)
    O.append((g[:j], [r for r in g[j + 1:].split(';') if r]))
games = []
for line in sys.stdin.read().split('\n'):
    if not line: continue
    c, v = line[0], line[1:]
    if c == 'G': games.append([O[int(v)][0], []])
    elif c == 'H': games.append([v, []])
    elif c == 'n': games[-1][1].append(v)
    elif c == 'o':
        gi, rr = v.split('.'); a, b = (rr.split('-') + [rr])[:2]
        games[-1][1].extend(O[int(gi)][1][int(a):int(b) + 1])
    else: raise SystemExit('ukendt linje: ' + line)
s = '#'.join(h + '~' + ';'.join(r) for h, r in games)
open(out, 'w', encoding='utf-8').write(s)
def h(s):
    v = 0
    for i, ch in enumerate(s): v = (v * 31 + ord(ch) * (i % 97 + 1)) % 1000000007
    return v
print(out.split('/')[-1], len(s), h(s), len(games), 'kampe', sum(len(r) for _, r in games), 'rækker')
