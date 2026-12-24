import numpy as np, pandas as pd, json, math, warnings, sys
warnings.filterwarnings('ignore')
from scipy.stats import nbinom
from sklearn.linear_model import PoissonRegressor
F = pd.read_pickle('/tmp/kk/F.pkl')
F = F[(F.n_h >= 3) & (F.n_a >= 3)].dropna(subset=['lga', 'h_k', 'a_k', 'h_f', 'a_f', 'oH']).copy()
# krympede holdtal: denne sæson blandet med sidste sæson (eller ligasnit) med vægt 6 kampe
for t in 'ha':
    n = F[f'n_{t}']
    for key, prior in (('k', F.lga / 2), ('ko', F.lga / 2), ('f', np.nan), ('fd', np.nan)):
        p = F[f'{t}_{key}_p']
        if key in ('f', 'fd'): prior = F.groupby(['lg', 'season'])[f'{t}_{key}'].transform('mean')
        p = p.fillna(prior)
        F[f'{t}_{key}s'] = (n * F[f'{t}_{key}'] + 6 * p) / (n + 6)
P = json.load(open('/home/user/bookiens-mareridt/tools/cards_params.json'))
def lam_v2(d, key, lga_col, cal):
    out = []
    for side in ('home', 'away'):
        par = P[key][side]; z = par['intercept']
        for c, mu, sd, b in zip(par['cols'], par['mu'], par['sd'], par['coef']):
            col = lga_col if c == 'lga' else c
            v = d[col] if not isinstance(col, float) else col
            z = z + b * (v - mu) / sd
        out.append(cal * np.exp(z))
    return out[0].values, out[1].values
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
    pb = nb_sf(0.5, lh, cm) * nb_sf(0.5, la, cm)
    L3 = ll(pb, ((d.hk.values > 0) & (d.ak.values > 0)).astype(float))
    return dict(model=name, n=len(d), snit_model=round(mt.mean(), 2), snit_faktisk=round(tot.mean(), 2), ll_samlet=round(L1, 4), ll_hold=round(L2, 4), ll_begge=round(L3, 4))
H_COLS = ['h_ks', 'h_k5', 'a_kos', 'lga', 'ref_dev', 'sup', 'close', 'h_fs', 'a_fds']
A_COLS = ['a_ks', 'a_k5', 'h_kos', 'lga', 'ref_dev', 'sup', 'close', 'a_fs', 'h_fds']
for c in ('h_k5', 'a_k5'): F[c] = F[c].fillna(F[c.replace('5', 's')])
def fit(train, ch=H_COLS, ca=A_COLS, alpha=1e-4):
    out = []
    for cols, y in ((ch, 'hk'), (ca, 'ak')):
        X = train[cols].values; mu = X.mean(0); sd = X.std(0) + 1e-9
        mdl = PoissonRegressor(alpha=alpha, max_iter=3000).fit((X - mu) / sd, train[y].values)
        out.append((cols, mu, sd, mdl))
    pr = lambda d, o: o[3].predict((d[o[0]].values - o[1]) / o[2])
    th, ta = pr(train, out[0]), pr(train, out[1])
    ct = disp(train.hk.values + train.ak.values, th + ta); cm = disp(np.r_[train.hk.values, train.ak.values], np.r_[th, ta])
    return out, ct, cm, lambda d: (pr(d, out[0]), pr(d, out[1]))
if __name__ == '__main__':
    te = F[F.season == '2627']; va = F[F.season == '2526']
    res = []
    for d, nm in ((va, '2526'), (te, '2627')):
        dd = d[(d.n_h >= 5) & (d.n_a >= 5)]
        for cal in (1.0, 1.19):
            for lc in (4.5, 'lga'):
                lh, la = lam_v2(dd.assign(lga45=4.5), 'frispark', 'lga45' if lc == 4.5 else 'lga', cal)
                res.append(score(lh, la, dd, P['frispark']['var_total'], P['frispark']['var_team'], f'{nm} v2 nu (CAL {cal}, lga {lc})'))
        base = dd.lga.values / 2
        res.append(score(base * 1.0, base * 1.0, dd, 1.18, 1.01, f'{nm} kun ligasnit'))
    tr = F[F.season.isin(['2122', '2223', '2324', '2425'])]
    out, ct, cm, pred = fit(tr)
    for d, nm in ((va, '2526'), (te, '2627')):
        dd = d[(d.n_h >= 5) & (d.n_a >= 5)]
        lh, la = pred(dd); res.append(score(lh, la, dd, ct, cm, f'{nm} v3 (trænet 21-25)'))
    tr2 = F[F.season.isin(['2122', '2223', '2324', '2425', '2526'])]
    out, ct, cm, pred = fit(tr2)
    dd = te[(te.n_h >= 5) & (te.n_a >= 5)]
    lh, la = pred(dd); res.append(score(lh, la, dd, ct, cm, f'2627 v3 (trænet 21-26)'))
    lh, la = pred(te); res.append(score(lh, la, te, ct, cm, f'2627 v3 alle kampe fra 3. runde'))
    print(pd.DataFrame(res).to_string(index=False))
    print('var', round(ct, 3), round(cm, 3))
    for o in out: print(dict(zip(o[0], np.round(o[3].coef_, 3))), round(o[3].intercept_, 3))
