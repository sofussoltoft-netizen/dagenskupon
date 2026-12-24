"""NBA-spillermodel til Kupon Klubbens NBA-bots (22/12).
Point-Peter (point), Rebound-Rasmus, Assist-Asger, Trepoint-Tobias (trepoint), Forsvars-Frede (steals/blocks),
Combo-Carl (point+rebounds+assists, point+rebounds, point+assists, rebounds+assists).

mu = forventede minutter x tal pr. minut (krympet: sidste 10 -> sæson -> sidste sæson -> liga/position)
     x modstanderens tilladte niveau^beta x hjemmefordel.
Fordeling: negativ binomial for rebounds/assists/trepoint/steals/blocks (backtest: velkalibreret);
point og kombinationer: empirisk residualfordeling (z = (x-mu)/sd(mu), sd^2 = c + d*mu, kvantiler pr. mu-spand),
fordi NB var for bred for point (sagde 75 %, ramte 79 %).
Parametre fittes i backtest_nba.py og gemmes i params.json.
"""
import numpy as np
from scipy.special import gammaln
from scipy.stats import nbinom

BASE = ['points', 'rebounds', 'assists', 'threes', 'steals', 'blocks']
COMBOS = {'pra': ['points', 'rebounds', 'assists'], 'pr': ['points', 'rebounds'], 'pa': ['points', 'assists'], 'ra': ['rebounds', 'assists'],
          'sb': ['steals', 'blocks']}  # sb (23/12): steals & blocks, negativ binomial (theta fittet i backtest, velkalibreret 60-95 %)
NB_STATS = ['rebounds', 'assists', 'threes', 'steals', 'blocks']
EMP_STATS = ['points', 'pra', 'pr', 'pa', 'ra']
EMP_BINS = {'points': [0, 10, 18, 999], 'pra': [0, 15, 27, 999], 'pr': [0, 13, 23, 999], 'pa': [0, 12, 22, 999], 'ra': [0, 5, 9, 999]}


def pos_group(p):
    p = (p or '').upper()
    return 'C' if p.startswith('C') else 'G' if p.startswith(('G', 'PG', 'SG')) else 'F'


def league_rates(df):
    return {g: {s: float(x[s].sum() / x['minutes'].sum()) for s in BASE} for g, x in df.groupby('pg')}


def minutes_hat(f, P):
    prev_mpg = (f['min_prev'] / f['gp_prev']).where(f['gp_prev'] > 0)
    base = prev_mpg.fillna(P['m0'])
    season_mpg = (f['min_cum'] + P['km'] * base) / (f['gp'] + P['km'])
    ewm = f['min_ewm'].fillna(season_mpg)
    m = P['a'] * ewm + (1 - P['a']) * season_mpg
    # anden dag i træk (23/12): faste spillere (24+ min) spiller som normalt, bænkspillere får flere minutter, når stjerner hviles
    b2b = np.where(season_mpg >= 24, P['b2b'], P.get('b2b_b', P['b2b']))
    m = m * np.where(f['rest'] == 1, b2b, 1.0)
    return np.clip(m, 1, 48)


def rate_hat(f, s, P, L):
    lr = f['pg'].map(lambda g: L[g][s])
    prior = (f[f'{s}_prev'].fillna(0) + P['k2'] * lr) / (f['min_prev'].fillna(0) + P['k2'])
    season = (f[f'{s}_cum'] + P['k1'] * prior) / (f['min_cum'] + P['k1'])
    return (f[f'{s}_l10'].fillna(0) + P['k3'] * season) / (f['min_l10'].fillna(0) + P['k3'])


def opp_adj(f, s, P):
    r = (f[f'alc_{s}'] / f[f'cum_{s}']).fillna(1.0)
    n = f['al_n'].fillna(0)
    r = 1 + (r - 1) * n / (n + 10)
    return np.power(r.clip(0.5, 1.5), P['beta'])


def mu(f, s, Pm, Ps, L):
    """Forventet værdi for en basis-stat eller en kombination."""
    if s in COMBOS:
        return sum(mu(f, b, Pm, Ps, L) for b in COMBOS[s])
    P = dict(Pm, **Ps[s])
    return minutes_hat(f, P) * rate_hat(f, s, P, L) * opp_adj(f, s, P) * np.where(f['home'] == 1, P['h'], 1.0)


def nb_ll(x, m, th):
    m = np.maximum(m, 1e-6)
    return gammaln(x + th) - gammaln(th) - gammaln(x + 1) + th * np.log(th / (th + m)) + x * np.log(m / (th + m))


def p_atleast(s, k, m, par):
    """P(X >= k). par = params['dist'][s]: {'theta'} for NB, {'c','d','q':[[kvantiler pr. spand]]} for empirisk."""
    m = np.maximum(np.asarray(m, float), 1e-6)
    if 'theta' in par:
        th = par['theta']
        return nbinom.sf(np.asarray(k) - 1, th, th / (th + m))
    sd = np.sqrt(np.maximum(par['c'] + par['d'] * m, 1.0))
    z = (np.asarray(k) - 0.5 - m) / sd
    out = np.empty_like(m)
    bins = par['bins']
    for i in range(len(bins) - 1):
        sel = (m >= bins[i]) & (m < bins[i + 1])
        q = np.asarray(par['q'][i])
        zz = np.broadcast_to(z, m.shape)[sel]
        out[sel] = 1 - np.interp(zz, q, np.linspace(0, 1, len(q)), left=0.0, right=1.0)
    return out


def role_group(start_l5):
    """Rolle ud fra de sidste 5 kampe: 'fast' (startede alle), 'bench' (startede ingen), 'mix' (nogle)."""
    s5 = np.nan_to_num(np.asarray(start_l5, float), nan=0.0)
    return np.where(s5 >= 0.999, 'fast', np.where(s5 <= 0.001, 'bench', 'mix'))


def calibrate(p, start_l5, cal):
    """Kalibrering pr. rolle (24/12, efter gennemgang af tabene): logit(p') = a + b*logit(p).
    Backtest 2026-27 (ude af sample): bænkspillere sagde 78,8 % og ramte 75,6 %, faste startere sagde 80,6 % og ramte 81,6 %.
    cal = params['cal'] = {'fast': [a, b], 'bench': [a, b], 'mix': [a, b]} (fittet i backtest_nba.fit_cal)."""
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    g = role_group(start_l5)
    a = np.vectorize(lambda x: cal[x][0])(g); b = np.vectorize(lambda x: cal[x][1])(g)
    return 1 / (1 + np.exp(-(a + b * np.log(p / (1 - p)))))

