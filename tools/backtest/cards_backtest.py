import glob, os, numpy as np, pandas as pd, warnings, json, sys
warnings.filterwarnings('ignore')
from collections import defaultdict
from scipy.stats import nbinom
from sklearn.linear_model import PoissonRegressor

rows = []
for f in sorted(glob.glob('/tmp/hc/raw/*.csv')):
    lg, s = os.path.basename(f)[:-4].split('_')
    try: d = pd.read_csv(f, encoding='latin1', on_bad_lines='skip')
    except Exception: continue
    need = ['HomeTeam', 'AwayTeam', 'HY', 'AY', 'HR', 'AR', 'HF', 'AF', 'Date']
    if not all(c in d.columns for c in need): continue
    d = d.dropna(subset=need).copy()
    d['Referee'] = d['Referee'] if 'Referee' in d.columns else np.nan
    o = {}
    for a, b, c in [('PSCH', 'PSCD', 'PSCA'), ('AvgCH', 'AvgCD', 'AvgCA'), ('B365H', 'B365D', 'B365A')]:
        if a in d.columns:
            for x, y in zip(['oH', 'oD', 'oA'], [a, b, c]):
                o[x] = o[x].fillna(d[y]) if x in o else d[y]
    d = d.assign(lg=lg, season=s, dt=pd.to_datetime(d['Date'], dayfirst=True, errors='coerce'), **o)
    rows.append(d[need[:-1] + ['Referee', 'lg', 'season', 'dt', 'oH', 'oD', 'oA']])
D = pd.concat(rows).dropna(subset=['dt', 'oH']).sort_values('dt').reset_index(drop=True)
D['hk'] = D.HY + D.HR; D['ak'] = D.AY + D.AR

st = defaultdict(list); lgs = defaultdict(lambda: [0, 0.0]); refs = defaultdict(list)
feat = []
def m(l, k, n=None):
    v = [x[k] for x in (l[-n:] if n else l)]
    return np.mean(v) if v else np.nan
for i, r in D.iterrows():
    k = (r.lg, r.season); H = st[k + (r.HomeTeam,)]; A = st[k + (r.AwayTeam,)]
    L = lgs[k]; lga = L[1] / L[0] if L[0] >= 20 else np.nan
    rf = refs[r.Referee] if isinstance(r.Referee, str) else []
    f = dict(lg=r.lg, season=r.season, n_h=len(H), n_a=len(A), lga=lga, hk=r.hk, ak=r.ak, oH=r.oH, oD=r.oD, oA=r.oA,
             ref_n=len(rf), ref_avg=np.mean(rf[-60:]) if rf else np.nan)
    for t, T in (('h', H), ('a', A)):
        f[t + '_k'] = m(T, 'k'); f[t + '_k5'] = m(T, 'k', 5); f[t + '_ko'] = m(T, 'ko')
        f[t + '_f'] = m(T, 'f'); f[t + '_fd'] = m(T, 'fd')
    feat.append(f)
    H.append(dict(k=r.hk, ko=r.ak, f=r.HF, fd=r.AF)); A.append(dict(k=r.ak, ko=r.hk, f=r.AF, fd=r.HF))
    L[0] += 1; L[1] += r.hk + r.ak
    if isinstance(r.Referee, str): refs[r.Referee].append(r.hk + r.ak)
F = pd.DataFrame(feat)
F = F[(F.n_h >= 5) & (F.n_a >= 5)].dropna(subset=['lga', 'h_k', 'a_k', 'h_f', 'a_f'])
inv = 1 / F.oH + 1 / F.oD + 1 / F.oA
F['sup'] = (1 / F.oH - 1 / F.oA) / inv; F['close'] = 1 - F.sup.abs()
F['ref_s'] = (F.ref_n.clip(0, 60) * F.ref_avg.fillna(0) + 8 * F.lga) / (F.ref_n.clip(0, 60) + 8)
F['has_ref'] = (F.ref_n >= 3).astype(int)
F['ref_dev'] = np.where(F.has_ref == 1, F.ref_s - F.lga, 0.0)
print('kampe', len(F), 'med dommer', int(F.has_ref.sum()))
train = F[F.season.isin(['2122', '2223', '2324'])]; test = F[F.season.isin(['2425', '2526'])]

def nb_sf(line, mu, c):
    c = max(c, 1.0001); r = mu / (c - 1); p = r / (r + mu)
    return 1 - nbinom.cdf(np.floor(line), r, p)
def disp(y, mu): return max(1.01, np.mean((y - mu) ** 2) / np.mean(mu))
def ll(p, y):
    p = np.clip(p, 1e-4, 1 - 1e-4); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
def score(lh, la, d, ct, cm, name):
    tot = d.hk.values + d.ak.values; mt = lh + la
    L1 = np.mean([ll(nb_sf(x, mt, ct), (tot > x).astype(float)) for x in [2.5, 3.5, 4.5, 5.5, 6.5]])
    L2 = np.mean([ll(nb_sf(x, mu, cm), (y > x).astype(float)) for x in [0.5, 1.5, 2.5] for mu, y in ((lh, d.hk.values), (la, d.ak.values))])
    pb = (nb_sf(0.5, lh, cm)) * (nb_sf(0.5, la, cm))
    L3 = ll(pb, ((d.hk.values > 0) & (d.ak.values > 0)).astype(float))
    return dict(model=name, ll_total=round(L1, 4), ll_hold=round(L2, 4), ll_begge=round(L3, 4), mae=round(np.mean(np.abs(tot - mt)), 3))

def old(d):
    lh = 0.7 * d.h_k + 0.3 * d.h_k5; la = 0.7 * d.a_k + 0.3 * d.a_k5
    tot = lh + la
    t2 = np.where(d.has_ref == 1, 0.5 * d.ref_s + 0.5 * tot, tot)
    sc = t2 / tot
    return (lh * sc).values, (la * sc).values

res = []
lh, la = old(test); res.append(score(lh, la, test, 1.3, 1.3, 'gammel Karl (var 1,3)'))
SETS = {
 'base': (['h_k', 'h_k5', 'a_ko', 'lga', 'ref_dev'], ['a_k', 'a_k5', 'h_ko', 'lga', 'ref_dev']),
 '+styrke': (['h_k', 'h_k5', 'a_ko', 'lga', 'ref_dev', 'sup', 'close'], ['a_k', 'a_k5', 'h_ko', 'lga', 'ref_dev', 'sup', 'close']),
 '+frispark': (['h_k', 'h_k5', 'a_ko', 'lga', 'ref_dev', 'sup', 'close', 'h_f', 'a_fd'], ['a_k', 'a_k5', 'h_ko', 'lga', 'ref_dev', 'sup', 'close', 'a_f', 'h_fd']),
}
keep = {}
for name, (ch, ca) in SETS.items():
    out = []
    for cols, y in ((ch, 'hk'), (ca, 'ak')):
        X = train[cols].values; mu = X.mean(0); sd = X.std(0) + 1e-9
        mdl = PoissonRegressor(alpha=1e-4, max_iter=3000).fit((X - mu) / sd, train[y].values)
        out.append((cols, mu, sd, mdl))
    pr = lambda d, o: o[3].predict((d[o[0]].values - o[1]) / o[2])
    th, ta = pr(train, out[0]), pr(train, out[1])
    ct = disp(train.hk.values + train.ak.values, th + ta); cm = disp(np.r_[train.hk.values, train.ak.values], np.r_[th, ta])
    res.append(score(pr(test, out[0]), pr(test, out[1]), test, ct, cm, f'ny {name} (var {ct:.2f}/{cm:.2f})'))
    keep[name] = (out, ct, cm)
R = pd.DataFrame(res); print(R.to_string(index=False))
# referee subset
tr = test[test.has_ref == 1]
lh, la = old(tr); r1 = score(lh, la, tr, 1.3, 1.3, 'gammel, kun kampe med dommer')
out, ct, cm = keep['+styrke']
pr = lambda d, o: o[3].predict((d[o[0]].values - o[1]) / o[2])
r2 = score(pr(tr, out[0]), pr(tr, out[1]), tr, ct, cm, 'ny +styrke, kun kampe med dommer')
print(pd.DataFrame([r1, r2]).to_string(index=False))
for nm in ['+styrke', '+frispark']:
    out = keep[nm][0]
    for o in out: print(nm, dict(zip(o[0], np.round(o[3].coef_, 3))))
# calibration over 4.5
out, ct, cm = keep['+styrke']
mt = pr(test, out[0]) + pr(test, out[1]); y = ((test.hk + test.ak) > 4.5).astype(int).values
lh, la = old(test); po = nb_sf(4.5, lh + la, 1.3); pn = nb_sf(4.5, mt, ct)
B = pd.DataFrame(dict(po=po, pn=pn, y=y))
for c in ['po', 'pn']:
    B['b'] = pd.cut(B[c], [0, .3, .4, .5, .6, .7, 1])
    print(c, B.groupby('b', observed=True).agg(n=('y', 'size'), forventet=(c, 'mean'), faktisk=('y', 'mean')).round(3).to_string())
import pickle; pickle.dump(dict(keep={k: (v[0], v[1], v[2]) for k, v in keep.items()}), open('/tmp/hc/cards_models.pkl', 'wb'))
R.to_csv('/tmp/hc/cards_results.csv', index=False)
