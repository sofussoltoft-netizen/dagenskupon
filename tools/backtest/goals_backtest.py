import glob, os, numpy as np, pandas as pd, warnings, math
warnings.filterwarnings('ignore')
from collections import defaultdict
from scipy.stats import poisson
rows = []
for f in sorted(glob.glob('/tmp/hc/raw/*.csv')):
    lg, s = os.path.basename(f)[:-4].split('_')
    try: d = pd.read_csv(f, encoding='latin1', on_bad_lines='skip')
    except Exception: continue
    need = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'Date', 'B365H', 'B365D', 'B365A', 'B365>2.5', 'B365<2.5']
    if not all(c in d.columns for c in need): continue
    extra = [c for c in ['PSCH', 'PSCD', 'PSCA', 'HST', 'AST'] if c in d.columns]
    d = d.dropna(subset=need)[need + extra].copy()
    d['lg'] = lg; d['season'] = s; d['dt'] = pd.to_datetime(d['Date'], dayfirst=True, errors='coerce')
    rows.append(d)
D = pd.concat(rows).dropna(subset=['dt']).sort_values('dt').reset_index(drop=True)
RHO = -0.10
def dc_matrix(lh, la, rho=RHO, n=10):
    M = np.outer(poisson.pmf(range(n), lh), poisson.pmf(range(n), la))
    M[0, 0] *= 1 - lh * la * rho; M[0, 1] *= 1 + lh * rho; M[1, 0] *= 1 + la * rho; M[1, 1] *= 1 - rho
    return M / M.sum()
st = defaultdict(list); lgs = defaultdict(lambda: [0, 0, 0])
out = []
for i, r in D.iterrows():
    k = (r.lg, r.season); H = st[k + (r.HomeTeam,)]; A = st[k + (r.AwayTeam,)]; L = lgs[k]
    if len(H) >= 6 and len(A) >= 6 and L[0] >= 40:
        lh_, la_ = L[1] / L[0], L[2] / L[0]; mu = (lh_ + la_) / 2
        W = 8
        def rate(T, key):
            v = [x[key] for x in T]; return (sum(v) + mu * W) / (len(v) + W)
        att_h = rate(H, 'gf') / mu; def_h = rate(H, 'ga') / mu; att_a = rate(A, 'gf') / mu; def_a = rate(A, 'ga') / mu
        # xG proxy from shots on target (0.3 goals per SOT approx), blend 50/50
        lam_h = lh_ * att_h * def_a; lam_a = la_ * att_a * def_h
        M = dc_matrix(lam_h, lam_a)
        pH, pD, pA = np.tril(M, -1).sum(), np.trace(M), np.triu(M, 1).sum()
        tot = np.add.outer(np.arange(10), np.arange(10)); pO = M[tot > 2.5].sum()
        btts = M[1:, 1:].sum()
        inv = 1 / r.B365H + 1 / r.B365D + 1 / r.B365A
        mH, mD, mA = (1 / r.B365H) / inv, (1 / r.B365D) / inv, (1 / r.B365A) / inv
        io = 1 / r['B365>2.5'] + 1 / r['B365<2.5']; mO = (1 / r['B365>2.5']) / io
        res = 0 if r.FTHG > r.FTAG else (1 if r.FTHG == r.FTAG else 2)
        out.append(dict(season=r.season, pH=pH, pD=pD, pA=pA, mH=mH, mD=mD, mA=mA, pO=pO, mO=mO, res=res,
                        over=int(r.FTHG + r.FTAG > 2.5), btts=int(r.FTHG > 0 and r.FTAG > 0), pB=btts,
                        oH=r.B365H, oD=r.B365D, oA=r.B365A, oO=r['B365>2.5'], oU=r['B365<2.5'],
                        cH=r.get('PSCH', np.nan), cD=r.get('PSCD', np.nan), cA=r.get('PSCA', np.nan)))
    H.append(dict(gf=r.FTHG, ga=r.FTAG)); A.append(dict(gf=r.FTAG, ga=r.FTHG)); L[0] += 1; L[1] += r.FTHG; L[2] += r.FTAG
O = pd.DataFrame(out); print('kampe', len(O))
def ll3(P, res): return -np.mean(np.log(np.clip(P[np.arange(len(res)), res], 1e-6, 1)))
def ll2(p, y): p = np.clip(p, 1e-6, 1 - 1e-6); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
R = []
for w in [0, 0.1, 0.2, 0.3, 0.4, 1.0]:
    P = (1 - w) * O[['mH', 'mD', 'mA']].values + w * O[['pH', 'pD', 'pA']].values
    po = (1 - w) * O.mO.values + w * O.pO.values
    # value bets ROI at bet365 opening odds when edge >= 5 %
    odds = O[['oH', 'oD', 'oA']].values; ev = P * odds - 1; sel = ev >= 0.05
    win = (np.arange(3)[None, :] == O.res.values[:, None])
    roi = (np.where(win, odds - 1, -1)[sel]).mean() if sel.sum() else np.nan
    evo = po * O.oO.values - 1; evu = (1 - po) * O.oU.values - 1
    so, su = evo >= 0.05, evu >= 0.05
    r_ou = np.r_[np.where(O.over.values[so] == 1, O.oO.values[so] - 1, -1), np.where(O.over.values[su] == 0, O.oU.values[su] - 1, -1)]
    lo = (odds >= 4) & sel
    roi_long = (np.where(win, odds - 1, -1)[lo]).mean() if lo.sum() else np.nan
    R.append(dict(w_model=w, ll_1x2=round(ll3(P, O.res.values), 4), ll_ou=round(ll2(po, O.over.values), 4),
                  n_val_1x2=int(sel.sum()), roi_1x2=round(roi * 100, 1), n_val_ou=int(so.sum() + su.sum()), roi_ou=round(r_ou.mean() * 100, 1) if len(r_ou) else None,
                  n_long=int(lo.sum()), roi_long=round(roi_long * 100, 1) if lo.sum() else None))
print(pd.DataFrame(R).to_string(index=False))
# BTTS model calibration (no market)
b = pd.DataFrame(dict(p=O.pB, y=O.btts)); b['bin'] = pd.cut(b.p, [0, .4, .5, .6, .7, 1])
print('BTTS model kalib:\n', b.groupby('bin', observed=True).agg(n=('y', 'size'), fv=('p', 'mean'), fk=('y', 'mean')).round(3).to_string())
# longshot bias: all outcomes by odds bucket at bet365
od = O[['oH', 'oD', 'oA']].values.ravel(); win = (np.arange(3)[None, :] == O.res.values[:, None]).ravel()
bk = pd.cut(od, [1, 1.6, 2.5, 4, 7, 1000])
print('ROI ved blindt at spille alle udfald, pr. odds-gruppe:\n', pd.DataFrame(dict(b=bk, r=np.where(win, od - 1, -1))).groupby('b', observed=True).r.agg(['size', 'mean']).round(3).to_string())
# CLV check: how often do value picks (w=0.4) beat Pinnacle closing
O.to_pickle('/tmp/hc/goals.pkl')
