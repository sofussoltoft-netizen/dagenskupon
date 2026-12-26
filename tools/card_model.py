"""Kortmodel ud fra spillernes egne kampe (Frederik 26/12 13:31: "Når du kigger på gule kort og hvilke spillere skal du også
kigge på alle spillerens sidste 100 kampe og se om du kan danne mønstre også videre").

Data: ESPN's kamprapporter for Premier League og Championship fra august 2024 (fil med linjer
M|id|dato|liga|hjemme-id|hjemme|ude-id|ude|mål|mål|moneylines, P|side|spiller-id|starter|position|ind|ud|frispark begået|
frispark mod|gule|røde, C|spiller-id|Y/R|minut, N|spiller-id|navn). Kun ligakampe (ikke pokal, Europa eller landskampe).

Modellen er en logistisk regression på startere: positionsgruppe, kort pr. 90 og frispark pr. 90 i de seneste op til 100
ligakampe (krympet mod positionens snit), hjemme/ude, holdets og modstanderens vinderchance (bet365 1X2), modstanderens
frispark trukket og kort fremprovokeret (seneste 40 kampe), eget holds kort, liga, forventede minutter, kort i de seneste 10
mod det lange snit, om han står på 4 eller 9 gule (et fra karantæne), kampe siden sidste kort og antal kampe i data.

Testet 26/12 på 19.558 startere i 2026 (modellen trænet på 2024-25): top 5 pr. kampdag ramte 26,5 % (modellen sagde 26,1 %);
bare at tage dem med flest kort pr. 90 ramte 23,4 %. bet365's kortpriser for sandsynlige startere summer til ca. 1,5 gange
det, historikken siger (26/12, 17 kampe), så 1/(odds x 1,12) er for højt. Bruges kun som bremse: chance = min(bet365, model).
"""
import collections, math, re, unicodedata

POS = ['G', 'CB', 'FB', 'DM', 'CM', 'AM', 'FW']


def pgrp(p):
    p = (p or '').upper()
    if p == 'G': return 'G'
    if p.startswith('CD') or p in ('CB', 'SW'): return 'CB'
    if p in ('LB', 'RB', 'LWB', 'RWB'): return 'FB'
    if p.startswith('DM'): return 'DM'
    if p.startswith('CM') or p in ('LM', 'RM', 'M'): return 'CM'
    if p.startswith('AM') or p in ('LW', 'RW'): return 'AM'
    if p.startswith('F') or p.startswith('CF') or p == 'S': return 'FW'
    return None


def season(d):
    y = int(d[:4]); return y if d[5:7] >= '07' else y - 1


def am2p(a):
    return None if a is None else (100 / (a + 100) if a > 0 else -a / (-a + 100))


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower().replace('-', ' ')
    return re.sub(r'[^a-z ]', '', s).strip()


def parse(path):
    M, names, cur = [], {}, None
    for l in open(path, encoding='utf-8'):
        f = l.rstrip('\n').split('|')
        if f[0] == 'M':
            ml = [float(x) if x not in ('', 'null') else None for x in f[10].split(',')] if len(f) > 10 and f[10] else None
            cur = dict(id=f[1], date=f[2], lg=f[3], t=[f[4], f[6]], tn=[f[5], f[7]], ml=ml, P=[]); M.append(cur)
        elif f[0] == 'P':
            side, pid, st, pos, inm, outm, fc, fs, y, r = f[1:11]
            cur['P'].append(dict(side=int(side), pid=pid, st=int(st), pos=pos, inm=None if inm == '' else int(float(inm)),
                                 outm=None if outm == '' else int(float(outm)), fc=float(fc), fs=float(fs), y=float(y), r=float(r)))
        elif f[0] == 'N':
            names[f[1]] = '|'.join(f[2:])
    seen, out = set(), []
    for m in sorted(M, key=lambda m: m['date']):
        if m['id'] in seen: continue
        seen.add(m['id']); out.append(m)
    return out, names


class CardModel:
    def __init__(self, path):
        self.M, self.names = parse(path)
        self.H = collections.defaultdict(list)   # pid -> (dato, min, kort, frispark, frispark mod, starter, sæson, gule)
        self.T = collections.defaultdict(list)   # hold-id -> (dato, egne kort, modstanderens kort, frispark, frispark mod)
        self.posc = collections.defaultdict(collections.Counter)
        self.last, self.lg, self.tname = {}, {}, {}
        rows = []
        for m in self.M:
            pr = None
            if m['ml'] and all(x is not None for x in m['ml']):
                ph, pd, pa = [am2p(x) for x in m['ml']]; s = ph + pd + pa; pr = (ph / s, pd / s, pa / s)
            sea = season(m['date']); tc = [0, 0]; tf = [0, 0]; tfs = [0, 0]
            for p in m['P']:
                tc[p['side']] += 1 if (p['y'] > 0 or p['r'] > 0) else 0; tf[p['side']] += p['fc']; tfs[p['side']] += p['fs']
            for p in m['P']:
                pid, side = p['pid'], p['side']
                mins = (p['outm'] if p['outm'] is not None else 93) if p['st'] else 93 - (p['inm'] if p['inm'] is not None else 70)
                mins = max(1, min(mins, 95)); card = 1 if (p['y'] > 0 or p['r'] > 0) else 0
                if p['st']:
                    g = pgrp(p['pos']) or (self.posc[pid].most_common(1)[0][0] if self.posc[pid] else 'NA')
                    r = self.state(pid, g, m['t'][side], m['t'][1 - side], 1 - side, pr and ((pr[0], pr[2])[side], (pr[2], pr[0])[side], pr[1]), m['lg'], m['date'])
                    r['card'] = card; r['date'] = m['date']; rows.append(r)
                self.H[pid].append((m['date'], mins, card, p['fc'], p['fs'], p['st'], sea, int(p['y'])))
                self.last[pid] = m['t'][side]
                if p['st'] and pgrp(p['pos']): self.posc[pid][pgrp(p['pos'])] += 1
            for s in (0, 1):
                self.T[m['t'][s]].append((m['date'], tc[s], tc[1 - s], tf[s], tfs[s])); self.lg[m['t'][s]] = m['lg']; self.tname[m['t'][s]] = m['tn'][s]
        self.rows = rows
        self._fit()
        self.byname = collections.defaultdict(list)
        for pid, nm in self.names.items(): self.byname[norm(nm)].append(pid)
        self.tn = {norm(v): k for k, v in self.tname.items()}

    def state(self, pid, g, me, opp, home, pr, lg, date):
        H = self.H[pid]; last = H[-100:]; sea = season(date); k = 0
        for h in reversed(H):
            if h[2]: break
            k += 1
        st = [h for h in H[-10:] if h[5]]; Tm = self.T[me][-40:]; O = self.T[opp][-40:]
        return dict(pos=g, n=len(H), n100=len(last), M100=sum(h[1] for h in last), K100=sum(h[2] for h in last), F100=sum(h[3] for h in last),
                    K10=sum(h[2] for h in H[-10:]), M10=sum(h[1] for h in H[-10:]), K5=sum(h[2] for h in H[-5:]),
                    st5=sum(1 for h in H[-5:] if h[5]), stmin=sum(h[1] for h in st) / len(st) if st else None, since=k if H else None,
                    seaY=sum(h[7] for h in H if h[6] == sea), home=home, pteam=pr[0] if pr else None, popp=pr[1] if pr else None,
                    pdraw=pr[2] if pr else None, tn=len(Tm), tK=sum(t[1] for t in Tm), on=len(O), oS=sum(t[4] for t in O),
                    oProv=sum(t[2] for t in O), lg=lg)

    def X(self, r, A=6):
        p = r['pos'] if r['pos'] in self.b90 else 'NA'; b = self.b90[p]
        k = (r['K100'] + A * b) / (r['M100'] / 90 + A); f = (r['F100'] + A * self.fb[p]) / (r['M100'] / 90 + A)
        k10 = (r['K10'] + 3 * k) / (r['M10'] / 90 + 3); em = (r['stmin'] or 80) / 90
        pt = r['pteam'] if r['pteam'] is not None else 0.37; po = r['popp'] if r['popp'] is not None else 0.37
        pdw = r['pdraw'] if r['pdraw'] is not None else 0.26
        oS = r['oS'] / r['on'] if r['on'] else 12; oP = r['oProv'] / r['on'] if r['on'] else 1.9; tK = r['tK'] / r['tn'] if r['tn'] else 1.9
        return [1.0 * (p == q) for q in POS] + [math.log(k), math.log(max(f, 0.2)), r['home'], pt - po, pdw, oS / 12, oP / 2, tK / 2,
                                                1.0 * (r['lg'] == 'eng.2'), math.log(em), math.log(k10 / k), 1.0 * (r['seaY'] == 4),
                                                1.0 * (r['seaY'] == 9), min(r['since'] or 0, 20) / 10, math.log(1 + r['n'])]

    def _fit(self):
        import numpy as np
        from sklearn.linear_model import LogisticRegression
        R = self.rows; cnt = collections.Counter(r['pos'] for r in R)
        self.b90 = {}; self.fb = {}
        for p in POS + ['NA']:
            c = [r['card'] for r in R if r['pos'] == p]; base = sum(c) / len(c) if len(c) > 50 else 0.15
            self.b90[p] = -math.log(1 - base)
            f = [r['F100'] / r['M100'] * 90 for r in R if r['pos'] == p and r['M100'] > 900]; self.fb[p] = sum(f) / len(f) if f else 1.0
        Xa = np.array([self.X(r) for r in R]); ya = np.array([r['card'] for r in R])
        self.m = LogisticRegression(C=10, max_iter=3000).fit(Xa, ya)
        # niveau: seneste år løb lidt varmere end de første sæsoner
        last = max(r['date'] for r in R)[:4]
        idx = [i for i, r in enumerate(R) if r['date'][:4] == last]
        if len(idx) > 2000:
            p = self.m.predict_proba(Xa[idx])[:, 1].mean(); y = ya[idx].mean()
            self.shift = math.log(y / (1 - y)) - math.log(p / (1 - p))
        else:
            self.shift = 0.0

    def team_id(self, name):
        AL = {'man city': 'manchester city', 'man utd': 'manchester united', 'wolverhampton': 'wolverhampton wanderers', 'wolves': 'wolverhampton wanderers',
              'qpr': 'queens park rangers', 'west brom': 'west bromwich albion', 'brighton': 'brighton  hove albion', 'bournemouth': 'afc bournemouth',
              'sheff utd': 'sheffield united', 'sheff wed': 'sheffield wednesday', 'nottm forest': 'nottingham forest', "nott'm forest": 'nottingham forest',
              'forest': 'nottingham forest', 'spurs': 'tottenham hotspur'}
        x = AL.get(norm(name), norm(name))
        if x in self.tn: return self.tn[x]
        c = [k for k in self.tn if k.startswith(x) or x in k]
        return self.tn[c[0]] if len(c) == 1 else (self.tn[min(c, key=len)] if c else None)

    def player(self, name, tids):
        n = norm(name); c = list(self.byname.get(n, []))
        if not c and n:
            parts = n.split()
            c = [p for k, v in self.byname.items() for p in v if k.split() and k.split()[-1] == parts[-1] and k[0] == n[0]]
        c = [p for p in c if self.last.get(p) in tids]
        return max(c, key=lambda p: len(self.H[p])) if c else None

    def predict(self, name, home, away, R, date):
        """name = bet365-navn, home/away = bet365-holdnavne, R = bet365 1X2 [1, X, 2]. -> dict eller None (ukendt spiller)."""
        tids = [self.team_id(home), self.team_id(away)]
        if None in tids: return None
        pid = self.player(name, tids)
        if not pid: return None
        me = self.last[pid]; side = tids.index(me); g = self.posc[pid].most_common(1)[0][0] if self.posc[pid] else 'CM'
        pr = None
        if R and all(R):
            ip = [1 / float(x) for x in R]; s = sum(ip); ph, pd, pa = [x / s for x in ip]; pr = ((ph, pa)[side], (pa, ph)[side], pd)
        r = self.state(pid, g, me, tids[1 - side], 1 - side, pr, self.lg.get(me, 'eng.1'), date)
        z = self.m.decision_function([self.X(r)])[0] + self.shift
        r.update(prob=1 / (1 + math.exp(-z)), pid=pid, team=(home, away)[side], f90=r['F100'] / max(r['M100'], 1) * 90)
        return r
