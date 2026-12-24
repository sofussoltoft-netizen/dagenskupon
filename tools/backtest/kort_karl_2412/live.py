exec(open('/tmp/kk/s/bt.py').read().split("if __name__ == '__main__':")[0])
import pickle, re, json
F = pd.read_pickle('/tmp/kk/F2.pkl').sort_values('dt', kind='stable').reset_index(drop=True)
M = pickle.load(open('/tmp/kk/models.pkl','rb')); o, ct, cm = M['v3 ewma']
pr = lambda d, x: x[3].predict((d[x[0]].values - x[1]) / x[2])
F['lh'] = pr(F, o[0]); F['la'] = pr(F, o[1])
def dyn(F, N=200, prior=30):
    cal = np.ones(len(F)); b = []
    for i, r in enumerate(F.itertuples()):
        a = sum(x[0] for x in b[-N:]); p = sum(x[1] for x in b[-N:]); cal[i] = (a + prior*4.3) / (p + prior*4.3)
        b.append((r.hk + r.ak, r.lh + r.la))
    return cal
F['c'] = dyn(F)
F['v2h'], F['v2a'] = lam_v2(F, 'frispark', 'lga', 1.19)
NAMES = {'Bayern München':'Bayern Munich','Werder Bremen':'Werder Bremen','HSV':'Hamburg','Frankfurt':'Ein Frankfurt','Köln':'FC Koln','Real Sociedad':'Sociedad','Racing Santander':'Santander','Racing':'Santander',
 'Manchester City':'Man City','Hull City':'Hull','Hull':'Hull','AC Milan':'Milan','Alavés':'Alaves','Deportivo La Coruña':'La Coruna','Rayo':'Vallecano','Málaga':'Malaga','Man Utd':'Man United','Athletic Bilbao':'Ath Bilbao','Real Betis':'Betis','Betis':'Betis'}
nm = lambda s: NAMES.get(s, s)
P = json.load(open('/home/user/bookiens-mareridt/data/picks.json'))
K = [p for p in P if p['bot'] == 'kort' and p['status'] in ('won','lost') and p['mkt'] == 'Kort']
rows = []
for p in K:
    h, a = [x.strip() for x in p['match'].split('–')]
    d = F[(F.dt == p['date']) & (F.home == nm(h)) & (F.away == nm(a))]
    if len(d) != 1: continue
    r = d.iloc[0]; s = p['sel']
    m = re.match(r'^(?:(.+?) )?(over|under) (\d+),5 kort$', s, re.I)
    def probs(lh, la):
        if m:
            team, ou, n = m.group(1), m.group(2).lower(), int(m.group(3)) + 0.5
            if team:
                side = 'h' if nm(team) == r.home or team in h else 'a'
                mu, var = (lh if side == 'h' else la), cm
                y = (r.hk if side == 'h' else r.ak)
            else: mu, var, y = lh + la, ct, r.hk + r.ak
            po = nb_sf(n, mu, var); return (po if ou == 'over' else 1 - po), int((y > n) == (ou == 'over'))
        if s.startswith('Begge hold får et kort'):
            pj = nb_sf(0.5, lh, cm) * nb_sf(0.5, la, cm); ja = not s.endswith('nej'); yj = int(r.hk >= 1 and r.ak >= 1)
            return (pj if ja else 1 - pj), int(yj == ja)
        if s.startswith('Begge hold får 2+ kort'):
            pj = nb_sf(1.5, lh, cm) * nb_sf(1.5, la, cm); ja = not s.endswith('nej'); yj = int(r.hk >= 2 and r.ak >= 2)
            return (pj if ja else 1 - pj), int(yj == ja)
        return None, None
    p3, y = probs(r.lh * r.c, r.la * r.c)
    if p3 is None: continue
    p3f, _ = probs(r.lh, r.la); p2, _ = probs(r.v2h, r.v2a)
    rows.append(dict(date=p['date'], match=p['match'], sel=s, odds=p['odds'], prob=p['prob'] / 100, st=int(p['status'] == 'won'), y=y, v3=p3, v3fast=p3f, v2=p2, mkt=1 / (p['odds'] * 1.07)))
R = pd.DataFrame(rows)
print('kort-spil med kampdata', len(R), 'af', len(K), '| afgørelse som vores:', (R.st == R.y).mean().round(3))
print(R[R.st != R.y][['date','match','sel','st','y']].to_string())
def br(p, y): return np.mean((p - y) ** 2)
for c in ('mkt', 'prob', 'v2', 'v3fast', 'v3'):
    print(f'{c:7s} Brier {br(R[c], R.st):.4f}  logloss {ll(R[c].values, R.st.values):.4f}  sagde {R[c].mean():.3f}  ramte {R.st.mean():.3f}')
for w in (0.25, 0.5, 0.75):
    b = w * R.v3 + (1 - w) * R.mkt; print(f'blend v3 {w}: Brier {br(b, R.st):.4f} logloss {ll(b.values, R.st.values):.4f} sagde {b.mean():.3f}')
R.to_csv('/tmp/kk/live.csv', index=False)
# bootstrap over kampe: v3 vs mkt
rng = np.random.default_rng(1); ms = R.match.unique(); wins = 0
for _ in range(2000):
    s = rng.choice(ms, len(ms)); d = pd.concat([R[R.match == x] for x in s])
    wins += br(d.v3, d.st) < br(d.mkt, d.st)
print('v3 bedre end bet365 i', wins / 2000, 'af gentrækningerne')
