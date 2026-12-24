"""Backtest af NBA-spillerbots (22/12).
Fit på sæson 2025-26, test ude af sample på 2026-27 (til og med i går). Til sidst refit på begge til live-brug.
Kør: python3 -I tools/nba/backtest_nba.py <mappe med player_box_*.parquet> [ud: params.json]
"""
import sys, json, numpy as np, pandas as pd
from scipy.optimize import minimize
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import model as M, features as F

THR = {'points': [5, 10, 15, 20, 25, 30, 35, 40], 'rebounds': [2, 4, 6, 8, 10, 12], 'assists': [2, 4, 6, 8, 10],
       'threes': [1, 2, 3, 4, 5], 'steals': [1, 2, 3], 'blocks': [1, 2, 3],
       'pra': [10, 15, 20, 25, 30, 35, 40, 45], 'pr': [10, 15, 20, 25, 30, 35], 'pa': [10, 15, 20, 25, 30, 35], 'ra': [5, 10, 15, 20],
       'sb': [1, 2, 3, 4, 5]}
ALL = M.BASE + list(M.COMBOS)


def prep(p):
    p = p.copy()
    p['pg'] = p['athlete_position_abbreviation'].map(M.pos_group)
    for c, parts in M.COMBOS.items():
        p[c] = sum(p[b] for b in parts)
    # sidste 5 værdier (til bet365's "Last 5"-sammenligning)
    g = p.groupby(['athlete_id', 'season'])
    for s in ALL:
        p[f'{s}_last5'] = list(zip(*[g[s].shift(i) for i in range(1, 6)]))
    return p


def fit_minutes(tr):
    def loss(v):
        P = dict(zip(['a', 'km', 'm0', 'b2b', 'b2b_b'], v))
        if not (0 <= P['a'] <= 1 and P['km'] > 0 and 0.8 < P['b2b'] < 1.2 and 0.8 < P['b2b_b'] < 1.2): return 1e12
        return np.mean((tr['minutes'] - M.minutes_hat(tr, P)) ** 2)
    r = minimize(loss, [0.4, 3, 15, 0.97, 1.0], method='Nelder-Mead', options={'maxiter': 1200})
    return {k: float(v) for k, v in zip(['a', 'km', 'm0', 'b2b', 'b2b_b'], r.x)}


def fit_base(tr, s, Pm, L):
    names = ['k1', 'k2', 'k3', 'beta', 'h']
    def loss(v):
        if np.any(np.array(v) <= 0): return 1e12
        Ps = {s: dict(zip(names, v[:5]))}
        return -np.mean(M.nb_ll(tr[s].values, M.mu(tr, s, Pm, Ps, L).values, v[5]))
    r = minimize(loss, [300, 300, 150, 0.5, 1.01, 10.0], method='Nelder-Mead', options={'maxiter': 2000, 'xatol': 1e-3, 'fatol': 1e-7})
    return {k: float(v) for k, v in zip(names, r.x[:5])}, float(r.x[5])


def fit_emp(x, m, bins):
    r2 = (x - m) ** 2
    c, d = np.linalg.lstsq(np.vstack([np.ones_like(m), m]).T, r2, rcond=None)[0]
    sd = np.sqrt(np.maximum(c + d * m, 1.0))
    z = (x - m) / sd
    lv = np.linspace(0, 1, 201)
    q = [np.quantile(z[(m >= bins[i]) & (m < bins[i + 1])], lv).round(4).tolist() for i in range(len(bins) - 1)]
    return {'c': float(c), 'd': float(d), 'bins': bins, 'q': q}


def fit_all(tr, L):
    Pm = fit_minutes(tr)
    trm = tr[M.minutes_hat(tr, Pm) >= 12]
    Ps, dist = {}, {}
    for s in M.BASE:
        Ps[s], th = fit_base(trm, s, Pm, L)
        if s in M.NB_STATS: dist[s] = {'theta': th}
    for s in M.EMP_STATS:
        dist[s] = fit_emp(trm[s].values, M.mu(trm, s, Pm, Ps, L).values, M.EMP_BINS[s])
    # steals & blocks (23/12): NB med egen theta på summen
    from scipy.optimize import minimize_scalar
    msb = M.mu(trm, 'sb', Pm, Ps, L).values
    dist['sb'] = {'theta': float(minimize_scalar(lambda th: -np.mean(M.nb_ll(trm['sb'].values, msb, th)), bounds=(0.5, 200), method='bounded').x)}
    return {'minutes': Pm, 'stats': Ps, 'dist': dist, 'league': L}


def pairs(df, s, prm, col='model'):
    m = M.mu(df, s, prm['minutes'], prm['stats'], prm['league']).values
    rows = []
    for k in THR[s]:
        p = M.p_atleast(s, k, m, prm['dist'][s])
        l5 = np.array([np.mean([v >= k for v in t if v == v]) if any(v == v for v in t) else np.nan for t in df[f'{s}_last5']])
        rows.append(pd.DataFrame({'p': p, 'y': (df[s].values >= k).astype(float), 'k': k, 'l5': l5, 'game': df['game_id'].values, 'start_l5': df['start_l5'].values,
                                  'date': df['game_date'].values, 'player': df['athlete_display_name'].values, 'stat': s, 'mu': m}))
    return pd.concat(rows, ignore_index=True)


def fit_cal(c):
    """Kalibrering pr. rolle (faste startere / bænk / skiftende) på ude-af-sample-forudsigelser (24/12)."""
    c = c[(c.p > 0.02) & (c.p < 0.995)]
    lg = np.log(c.p / (1 - c.p)); g = M.role_group(c.start_l5.values); out = {}
    for grp in ('fast', 'bench', 'mix'):
        m = g == grp; x, y = lg[m].values, c.y[m].values
        def loss(v):
            q = np.clip(1 / (1 + np.exp(-(v[0] + v[1] * x))), 1e-9, 1 - 1e-9)
            return -np.mean(y * np.log(q) + (1 - y) * np.log(1 - q))
        out[grp] = [round(float(v), 4) for v in minimize(loss, [0, 1], method='Nelder-Mead').x]
    return out


def table(c, col='p'):
    c = c.copy(); c['b'] = pd.cut(c[col], [0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0], include_lowest=False)
    return c.groupby('b', observed=True).agg(n=('y', 'size'), pred=(col, 'mean'), hit=('y', 'mean')).round(3)


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/nba_dl'
    outp = sys.argv[2] if len(sys.argv) > 2 else __file__.rsplit('/', 1)[0] + '/params.json'
    d = F.load(src, [2025, 2026, 2027])
    p = prep(F.player_features(d))
    sub = lambda x: x[x.gp >= 3]
    L = M.league_rates(p[p.season == 2025])
    prm = fit_all(sub(p[p.season == 2026]), L)
    te = sub(p[p.season == 2027]); te = te[M.minutes_hat(te, prm['minutes']) >= 12]
    print('Testsæson 2026-27:', len(te), 'spillerkampe,', te.game_id.nunique(), 'kampe')
    allc = []
    for s in ALL:
        c = pairs(te, s, prm); allc.append(c)
        cc = c[(c.p > 0.5) & (c.p < 0.995)]
        print(f'\n== {s}  Brier {np.mean((cc.p - cc.y) ** 2):.4f}')
        print(table(cc).to_string())
    C = pd.concat(allc, ignore_index=True)
    # bet365 "Last 5" (fx 5/5 over linjen) mod virkeligheden
    print('\n== bet365 "Last 5" alene: hvor ofte går det hjem?')
    l5 = C.dropna(subset=['l5']).copy(); l5['hits5'] = (l5.l5 * 5).round()
    print(l5.groupby('hits5').agg(n=('y', 'size'), hit=('y', 'mean'), model=('p', 'mean')).round(3).to_string())
    # simuleret "3 sikreste pr. dag": højeste modelchance blandt 70-90 % (svarer til odds ca. 1,20-1,45), ét spil pr. kamp
    sel = []
    for dte, g in C[(C.p >= 0.70) & (C.p <= 0.90)].groupby('date'):
        g = g.sort_values('p', ascending=False); used = set(); n = 0
        for _, r in g.iterrows():
            if r.game in used: continue
            sel.append(r); used.add(r.game); n += 1
            if n == 3: break
    S = pd.DataFrame(sel)
    print(f'\n== Simuleret "3 sikreste pr. dag" (ét pr. kamp): {len(S)} spil, forventet {S.p.mean():.3f}, ramt {S.y.mean():.3f}')
    print(S.groupby('stat').agg(n=('y', 'size'), pred=('p', 'mean'), hit=('y', 'mean')).round(3).to_string())
    # kalibrering pr. rolle (24/12): fit på okt-nov, test på december, til sidst fit på hele testsæsonen
    C['dt'] = pd.to_datetime(C.date); tr_, ts_ = C[C.dt < '2026-12-01'], C[C.dt >= '2026-12-01'].copy()
    cal_tr = fit_cal(tr_); ts_['q'] = M.calibrate(ts_.p.values, ts_.start_l5.values, cal_tr); ts_['grp'] = M.role_group(ts_.start_l5.values)
    for col in ('p', 'q'):
        z = ts_[(ts_[col] >= 0.7) & (ts_[col] <= 0.9)]
        print(f'\n== december, sikker zone 70-90 % ({"rå" if col == "p" else "kalibreret"})')
        print(z.groupby('grp').agg(n=('y', 'size'), pred=(col, 'mean'), hit=('y', 'mean')).round(3).to_string())
    cal = fit_cal(C)
    # refit på begge sæsoner til live-brug
    L2 = M.league_rates(p[p.season.isin([2025, 2026])])
    live = fit_all(sub(p[p.season.isin([2026, 2027])]), L2)
    live['cal'] = cal
    json.dump(live, open(outp, 'w'))
    print('\nGemt live-parametre i', outp)
