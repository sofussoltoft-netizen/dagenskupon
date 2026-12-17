"""Build pre-match corner features from football-data CSVs (no leakage: only earlier matches)."""
import glob, os, numpy as np, pandas as pd
from collections import defaultdict, deque

rows = []
for f in sorted(glob.glob('/tmp/hc/raw/*.csv')):
    lg, s = os.path.basename(f)[:-4].split('_')
    try:
        d = pd.read_csv(f, encoding='latin1', on_bad_lines='skip')
    except Exception:
        continue
    need = ['HomeTeam', 'AwayTeam', 'HC', 'AC', 'HS', 'AS', 'HST', 'AST', 'Date']
    if not all(c in d.columns for c in need):
        continue
    d = d.dropna(subset=need)
    d['lg'] = lg; d['season'] = s
    d['dt'] = pd.to_datetime(d['Date'], dayfirst=True, errors='coerce')
    # closing 1X2 odds: prefer Pinnacle closing, then avg closing, then B365
    for a, b, c in [('PSCH', 'PSCD', 'PSCA'), ('AvgCH', 'AvgCD', 'AvgCA'), ('B365H', 'B365D', 'B365A'), ('PSH', 'PSD', 'PSA')]:
        if a in d.columns:
            for x, y in zip(['oH', 'oD', 'oA'], [a, b, c]):
                d[x] = d[x].fillna(d[y]) if x in d.columns else d[y]
    rows.append(d[need[:-1] + ['lg', 'season', 'dt', 'oH', 'oD', 'oA']])
D = pd.concat(rows).dropna(subset=['dt']).sort_values(['dt']).reset_index(drop=True)
print('matches', len(D))

K = 5
feat = []
# per (lg,season) state
st = defaultdict(lambda: defaultdict(list))   # key (lg,s,team) -> list of dict per match
lgsum = defaultdict(lambda: [0, 0.0])
h2h = defaultdict(list)
prev_season_team = {}  # (lg,team) -> last season avg corners for/against
season_hist = defaultdict(list)

def avg(lst, key, n=None):
    v = [x[key] for x in (lst[-n:] if n else lst)]
    return (np.mean(v), len(v)) if v else (np.nan, 0)

for i, r in D.iterrows():
    k = (r.lg, r.season)
    H = st[k][r.HomeTeam]; A = st[k][r.AwayTeam]
    L = lgsum[k]
    lgavg = L[1] / L[0] if L[0] >= 20 else np.nan
    f = dict(idx=i, lg=r.lg, season=r.season, n_h=len(H), n_a=len(A), lgavg=lgavg,
             HC=r.HC, AC=r.AC, oH=r.oH, oD=r.oD, oA=r.oA)
    for tag, T in (('h', H), ('a', A)):
        f[tag + '_cf'], _ = avg(T, 'cf'); f[tag + '_ca'], _ = avg(T, 'ca')
        f[tag + '_cf5'], _ = avg(T, 'cf', K); f[tag + '_ca5'], _ = avg(T, 'ca', K)
        f[tag + '_sf'], _ = avg(T, 'sf'); f[tag + '_sa'], _ = avg(T, 'sa')
        f[tag + '_stf'], _ = avg(T, 'stf')
    hh = [x for x in H if x['home']]; aa = [x for x in A if not x['home']]
    f['h_cf_home'], f['n_hh'] = avg(hh, 'cf'); f['h_ca_home'], _ = avg(hh, 'ca')
    f['a_cf_away'], f['n_aa'] = avg(aa, 'cf'); f['a_ca_away'], _ = avg(aa, 'ca')
    hk = tuple(sorted([r.HomeTeam, r.AwayTeam]))
    f['h2h_tot'] = np.mean(h2h[hk][-4:]) if h2h[hk] else np.nan
    f['n_h2h'] = len(h2h[hk])
    feat.append(f)
    H.append(dict(home=True, cf=r.HC, ca=r.AC, sf=r.HS, sa=r.AS, stf=r.HST))
    A.append(dict(home=False, cf=r.AC, ca=r.HC, sf=r.AS, sa=r.HS, stf=r.AST))
    L[0] += 1; L[1] += (r.HC + r.AC) / 2
    h2h[hk].append(r.HC + r.AC)

F = pd.DataFrame(feat)
F.to_pickle('/tmp/hc/feat.pkl')
print(F.describe().T[['count', 'mean']].round(2).to_string())
