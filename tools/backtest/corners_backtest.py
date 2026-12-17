import numpy as np, pandas as pd, json
from scipy.stats import nbinom, poisson
from sklearn.linear_model import PoissonRegressor

F = pd.read_pickle('/tmp/hc/feat.pkl')
F = F[(F.n_h >= 5) & (F.n_a >= 5)].copy()
F = F.dropna(subset=['h_cf', 'a_cf', 'oH', 'oA', 'oD', 'lgavg'])
inv = 1 / F.oH + 1 / F.oD + 1 / F.oA
F['pH'] = (1 / F.oH) / inv; F['pA'] = (1 / F.oA) / inv
F['sup'] = F.pH - F.pA
S = 5.0
def shr(x, n, base):
    return np.where(np.isnan(x), base, (n * np.nan_to_num(x) + S * base) / (n + S))
F['h_home_cf'] = shr(F.h_cf_home.values, F.n_hh.values, F.h_cf.values)
F['h_home_ca'] = shr(F.h_ca_home.values, F.n_hh.values, F.h_ca.values)
F['a_away_cf'] = shr(F.a_cf_away.values, F.n_aa.values, F.a_cf.values)
F['a_away_ca'] = shr(F.a_ca_away.values, F.n_aa.values, F.a_ca.values)
F['h2h'] = F.h2h_tot.fillna(2 * F.lgavg)
F['h2h_w'] = F.n_h2h.clip(0, 4) / 4 * (F.h2h - 2 * F.lgavg)
train = F[F.season.isin(['2122', '2223', '2324'])]
test = F[F.season.isin(['2425', '2526'])]
print('train', len(train), 'test', len(test))

def old(d):
    lh = 0.5 * ((0.7 * d.h_cf + 0.3 * d.h_cf5) + (0.7 * d.a_ca + 0.3 * d.a_ca5))
    la = 0.5 * ((0.7 * d.a_cf + 0.3 * d.a_cf5) + (0.7 * d.h_ca + 0.3 * d.h_ca5))
    return lh.values, la.values

SETS = {
 'base': (['h_cf', 'h_cf5', 'a_ca', 'a_ca5', 'lgavg'], ['a_cf', 'a_cf5', 'h_ca', 'h_ca5', 'lgavg']),
 '+styrke': (['h_cf', 'h_cf5', 'a_ca', 'a_ca5', 'lgavg', 'sup'], ['a_cf', 'a_cf5', 'h_ca', 'h_ca5', 'lgavg', 'sup']),
 '+hjem/ude': (['h_cf', 'h_cf5', 'a_ca', 'a_ca5', 'lgavg', 'sup', 'h_home_cf', 'a_away_ca'], ['a_cf', 'a_cf5', 'h_ca', 'h_ca5', 'lgavg', 'sup', 'a_away_cf', 'h_home_ca']),
 '+skud': (['h_cf', 'h_cf5', 'a_ca', 'a_ca5', 'lgavg', 'sup', 'h_home_cf', 'a_away_ca', 'h_sf', 'a_sa', 'h_stf'], ['a_cf', 'a_cf5', 'h_ca', 'h_ca5', 'lgavg', 'sup', 'a_away_cf', 'h_home_ca', 'a_sf', 'h_sa', 'a_stf']),
}
SETS['+h2h'] = tuple(x + ['h2h_w'] for x in SETS['+skud'])

def fit(cols, y, d):
    X = d[cols].values
    mu, sd = X.mean(0), X.std(0) + 1e-9
    m = PoissonRegressor(alpha=1e-4, max_iter=2000).fit((X - mu) / sd, d[y].values)
    return lambda e: m.predict((e[cols].values - mu) / sd), m

def disp(y, m):
    return max(1.01, np.mean((y - m) ** 2) / np.mean(m))

def nb_cdf(k, m, c):
    r = m / (c - 1); p = r / (r + m)
    return nbinom.cdf(k, r, p)

def score(lh, la, d, c_tot, c_team, name):
    tot = d.HC.values + d.AC.values; mt = lh + la
    out = {}
    ll = []; br = []
    for line in [7.5, 8.5, 9.5, 10.5, 11.5, 12.5]:
        po = 1 - nb_cdf(np.floor(line), mt, c_tot)
        po = np.clip(po, 1e-4, 1 - 1e-4)
        y = (tot > line).astype(float)
        ll.append(-np.mean(y * np.log(po) + (1 - y) * np.log(1 - po)))
        br.append(np.mean((po - y) ** 2))
    tl = []
    for line in [3.5, 4.5, 5.5]:
        for m_, yy in ((lh, d.HC.values), (la, d.AC.values)):
            po = np.clip(1 - nb_cdf(np.floor(line), m_, c_team), 1e-4, 1 - 1e-4)
            y = (yy > line).astype(float)
            tl.append(-np.mean(y * np.log(po) + (1 - y) * np.log(1 - po)))
    out = dict(model=name, logloss_total=np.mean(ll), brier_total=np.mean(br), logloss_team=np.mean(tl),
               mae_total=np.mean(np.abs(tot - mt)))
    return out

res = []
# old model with its assumed dispersion 1.5
lh, la = old(test)
res.append(score(lh, la, test, 1.5, 1.5, 'gammel Henning (var 1,5)'))
lh_tr, la_tr = old(train)
c_old = disp(train.HC.values + train.AC.values, lh_tr + la_tr)
c_old_t = disp(np.r_[train.HC.values, train.AC.values], np.r_[lh_tr, la_tr])
res.append(score(lh, la, test, c_old, c_old_t, f'gammel Henning (var målt {c_old:.2f})'))
# naive: league average
m0 = test.lgavg.values
res.append(score(m0 * 1.1, m0 * 0.9, test, c_old, c_old_t, 'kun ligasnit'))
best = None
for name, (ch, ca) in SETS.items():
    ph, mh = fit(ch, 'HC', train); pa, ma = fit(ca, 'AC', train)
    th, ta = ph(train), pa(train)
    c_t = disp(train.HC.values + train.AC.values, th + ta)
    c_tm = disp(np.r_[train.HC.values, train.AC.values], np.r_[th, ta])
    r = score(ph(test), pa(test), test, c_t, c_tm, f'ny: {name} (var {c_t:.2f})')
    res.append(r)
    if name == '+skud':
        best = (ph, pa, c_t, c_tm, ch, ca, mh, ma)
R = pd.DataFrame(res)
print(R.round(4).to_string(index=False))

# calibration of best on test, total over 9.5
ph, pa, c_t, c_tm, ch, ca, mh, ma = best
mt = ph(test) + pa(test); tot = test.HC.values + test.AC.values
po = 1 - nb_cdf(9, mt, c_t)
lh, la = old(test); po_old = 1 - nb_cdf(9, lh + la, 1.5)
b = pd.DataFrame(dict(p=po, p_old=po_old, y=(tot > 9.5).astype(int)))
b['bin'] = pd.cut(b.p, [0, .3, .4, .5, .6, .7, 1])
print('\nKalibrering ny, over 9,5:\n', b.groupby('bin', observed=True).agg(n=('y', 'size'), forventet=('p', 'mean'), faktisk=('y', 'mean')).round(3))
b['bin_old'] = pd.cut(b.p_old, [0, .3, .4, .5, .6, .7, 1])
print('\nKalibrering gammel, over 9,5:\n', b.groupby('bin_old', observed=True).agg(n=('y', 'size'), forventet=('p_old', 'mean'), faktisk=('y', 'mean')).round(3))
print('\nKoef hjem:', dict(zip(ch, np.round(mh.coef_, 3))))
print('Koef ude:', dict(zip(ca, np.round(ma.coef_, 3))))
R.to_csv('/tmp/hc/results.csv', index=False)
