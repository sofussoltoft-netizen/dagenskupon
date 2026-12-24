import glob, os, numpy as np, pandas as pd, warnings, pickle
warnings.filterwarnings('ignore')
from collections import defaultdict
rows = []
for f in sorted(glob.glob('/tmp/kk/raw/*.csv')):
    lg, s = os.path.basename(f)[:-4].split('_')
    d = pd.read_csv(f, encoding='latin1', on_bad_lines='skip')
    d.columns = [c.replace('\ufeff','').replace('ï»¿','') for c in d.columns]
    need = ['HomeTeam', 'AwayTeam', 'HY', 'AY', 'HR', 'AR', 'HF', 'AF', 'Date']
    if not all(c in d.columns for c in need): print('mangler', f); continue
    d = d.dropna(subset=need).copy()
    if 'Referee' not in d.columns: d['Referee'] = np.nan
    o = {}
    for a, b, c in [('PSCH', 'PSCD', 'PSCA'), ('AvgCH', 'AvgCD', 'AvgCA'), ('B365CH', 'B365CD', 'B365CA'), ('B365H', 'B365D', 'B365A')]:
        if a in d.columns:
            for x, y in zip(['oH', 'oD', 'oA'], [a, b, c]):
                o[x] = o[x].fillna(d[y]) if x in o else d[y]
    o2 = {}
    for x, y in zip(['pH', 'pD', 'pA'], ['B365H', 'B365D', 'B365A']):
        o2[x] = d[y] if y in d.columns else np.nan
    d = d.assign(lg=lg, season=s, dt=pd.to_datetime(d['Date'], dayfirst=True, errors='coerce'), **o, **o2)
    rows.append(d[need[:-1] + ['Referee', 'lg', 'season', 'dt', 'oH', 'oD', 'oA', 'pH', 'pD', 'pA']].copy())
D = pd.concat(rows).dropna(subset=['dt', 'oH']).sort_values('dt', kind='stable').reset_index(drop=True)
D['hk'] = D.HY + D.HR; D['ak'] = D.AY + D.AR
SEAS = sorted(D.season.unique()); prev = {s: SEAS[i-1] if i else None for i, s in enumerate(SEAS)}
st = defaultdict(list); lgs = defaultdict(lambda: [0, 0.0]); refs = defaultdict(list)
lgr = defaultdict(list); ew = {}
HL = 10
def ewget(team, key):
    e = ew.get(team)
    return e[key] / e['w'] if e and e['w'] > 0 else np.nan
def ewadd(team, vals):
    a = 0.5 ** (1 / HL); e = ew.setdefault(team, dict(w=0.0, k=0.0, ko=0.0, f=0.0, fd=0.0, n=0))
    for kk in ('w', 'k', 'ko', 'f', 'fd'): e[kk] *= a
    e['w'] += 1; e['n'] += 1
    for kk, v in vals.items(): e[kk] += v
feat = []
def m(l, k, n=None):
    v = [x[k] for x in (l[-n:] if n else l)]
    return np.mean(v) if v else np.nan
for r in D.itertuples():
    k = (r.lg, r.season); H = st[k + (r.HomeTeam,)]; A = st[k + (r.AwayTeam,)]
    pk = (r.lg, prev[r.season]); HP = st.get(pk + (r.HomeTeam,), []); AP = st.get(pk + (r.AwayTeam,), [])
    L = lgs[k]; LP = lgs.get(pk, [0, 0.0])
    lga = L[1] / L[0] if L[0] >= 20 else (LP[1] / LP[0] if LP[0] else np.nan)
    lga_p = LP[1] / LP[0] if LP[0] else np.nan
    rf = refs[r.Referee] if isinstance(r.Referee, str) else []
    LR = lgr[r.lg]
    f0 = dict(lg_r=np.mean(LR[-60:]) if len(LR) >= 30 else np.nan)
    for t, tm in (('h', (r.lg, r.HomeTeam)), ('a', (r.lg, r.AwayTeam))):
        for kk in ('k', 'ko', 'f', 'fd'): f0[f'{t}_{kk}e'] = ewget(tm, kk)
        f0[f'{t}_ne'] = ew.get(tm, {}).get('n', 0)
    f = dict(**f0, i=r.Index, lg=r.lg, season=r.season, dt=r.dt, home=r.HomeTeam, away=r.AwayTeam, ref=r.Referee if isinstance(r.Referee, str) else None,
             n_h=len(H), n_a=len(A), np_h=len(HP), np_a=len(AP), lga=lga, lga_p=lga_p, lgn=L[0], hk=r.hk, ak=r.ak,
             oH=r.oH, oD=r.oD, oA=r.oA, pH=r.pH, pD=r.pD, pA=r.pA, ref_n=len(rf), ref_avg=np.mean(rf[-60:]) if rf else np.nan,
             HY=r.HY, AY=r.AY, HR=r.HR, AR=r.AR)
    for t, T, TP in (('h', H, HP), ('a', A, AP)):
        for key in ('k', 'ko', 'f', 'fd'):
            f[f'{t}_{key}'] = m(T, key); f[f'{t}_{key}_p'] = m(TP, key)
        f[t + '_k5'] = m(T, 'k', 5)
    feat.append(f)
    H.append(dict(k=r.hk, ko=r.ak, f=r.HF, fd=r.AF)); A.append(dict(k=r.ak, ko=r.hk, f=r.AF, fd=r.HF))
    L[0] += 1; L[1] += r.hk + r.ak
    lgr[r.lg].append(r.hk + r.ak)
    ewadd((r.lg, r.HomeTeam), dict(k=r.hk, ko=r.ak, f=r.HF, fd=r.AF)); ewadd((r.lg, r.AwayTeam), dict(k=r.ak, ko=r.hk, f=r.AF, fd=r.HF))
    if isinstance(r.Referee, str): refs[r.Referee].append(r.hk + r.ak)
F = pd.DataFrame(feat)
inv = 1 / F.oH + 1 / F.oD + 1 / F.oA
F['sup'] = (1 / F.oH - 1 / F.oA) / inv; F['close'] = 1 - F.sup.abs()
F['ref_s'] = (F.ref_n.clip(0, 60) * F.ref_avg.fillna(0) + 8 * F.lga) / (F.ref_n.clip(0, 60) + 8)
F['has_ref'] = (F.ref_n >= 3).astype(int)
F['ref_dev'] = np.where(F.has_ref == 1, F.ref_s - F.lga, 0.0)
F.to_pickle('/tmp/kk/F.pkl')
print(len(F), F.groupby('season').size().to_dict())
