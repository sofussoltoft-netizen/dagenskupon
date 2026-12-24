"""Hjørne-Henning v2: corner model fitted on 14,075 matches (10 European leagues, 2021-2026,
football-data.co.uk). Backtest 2024-26 (5,547 matches): team-corner log-loss 0.6425 -> 0.6167,
total-corner log-loss 0.6162 -> 0.6116. Old v1 was overconfident at the extremes (said 72 %, hit 59 %).
What mattered: team strength from 1X2 odds. Home/away split, shots and H2H added nothing (left out).

Usage: python3 tools/corners.py in.json out.json
in.json: list of {id, h_cf, h_cf5, h_ca, h_ca5, a_cf, a_cf5, a_ca, a_ca5, oH, oD, oA, lgavg?,
          market?: {line: [over_odds, under_odds]}}
  *_cf = corners for per match (season, league+Europe), *_cf5 = last 5, *_ca = corners against.
"""
import json, math, sys, os
P = json.load(open(os.path.join(os.path.dirname(__file__), 'corners_params.json')))
VAR = P['var_total']          # measured variance/mean for match total (about 1.16)
VAR_TEAM = 1.41               # measured on 28,150 team-matches
W_MODEL = 0.6                 # model vs bet365 no-vig. 24/12: 0.4 -> 0.6 (model calibrated on 5,547 test matches; on 70 live bets it beat bet365, Brier 0.157 vs 0.171)
LG = 4.93

def _lam(side, f):
    p = P[side]; z = p['intercept']
    for c, mu, sd, b in zip(p['cols'], p['mu'], p['sd'], p['coef']):
        z += b * (f[c] - mu) / sd
    return math.exp(z)

def lambdas(m):
    inv = 1 / m['oH'] + 1 / m['oD'] + 1 / m['oA']
    sup = (1 / m['oH'] - 1 / m['oA']) / inv
    lg = m.get('lgavg') or LG
    fh = dict(h_cf=m['h_cf'], h_cf5=m.get('h_cf5', m['h_cf']), a_ca=m['a_ca'], a_ca5=m.get('a_ca5', m['a_ca']), lgavg=lg, sup=sup)
    fa = dict(a_cf=m['a_cf'], a_cf5=m.get('a_cf5', m['a_cf']), h_ca=m['h_ca'], h_ca5=m.get('h_ca5', m['h_ca']), lgavg=lg, sup=sup)
    return _lam('home', fh), _lam('away', fa)

def nb_pmf_list(mean, var, kmax=40):
    if var <= 1.0001:
        return [math.exp(-mean) * mean ** k / math.factorial(k) for k in range(kmax + 1)]
    r = mean / (var - 1); p = r / (r + mean)
    out = []
    for k in range(kmax + 1):
        out.append(math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(p) + k * math.log(1 - p)))
    return out

def p_over(mean, line, var):
    pm = nb_pmf_list(mean, var)
    return sum(pm[k] for k in range(len(pm)) if k > line)

def run(m):
    lh, la = lambdas(m)
    out = dict(id=m.get('id'), lam_h=round(lh, 2), lam_a=round(la, 2), lam_tot=round(lh + la, 2), lines={})
    for line in [7.5, 8.5, 9.5, 10.5, 11.5, 12.5]:
        out['lines'][str(line)] = round(p_over(lh + la, line, VAR), 4)
    out['team'] = {s: {str(l): round(p_over(lam, l, VAR_TEAM), 4) for l in [2.5, 3.5, 4.5, 5.5, 6.5]} for s, lam in (('h', lh), ('a', la))}
    for line, (oo, ou) in (m.get('market') or {}).items():
        mo = (1 / oo) / (1 / oo + 1 / ou)
        pm = p_over(lh + la, float(line), VAR)
        pb = W_MODEL * pm + (1 - W_MODEL) * mo
        out.setdefault('blend', {})[line] = dict(over=round(pb, 4), under=round(1 - pb, 4),
                                                 val_over=round(pb * oo - 1, 4), val_under=round((1 - pb) * ou - 1, 4))
    return out

if __name__ == '__main__':
    data = json.load(open(sys.argv[1]))
    json.dump([run(m) for m in data], open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
