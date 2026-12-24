"""Kort-Karl v2: card model fitted on 8,528 matches (10 European leagues 2021-24, football-data.co.uk),
tested on 5,547 matches 2024-26. Log-loss vs v1: total lines 0.5755 -> 0.5574, team lines 0.5658 -> 0.5429,
both teams carded 0.5494 -> 0.5210. v1 was overconfident on OVER (said 73 %, hit 54 %).
What matters: the team's own cards, the cards the OPPONENT usually provokes, underdog status (more cards),
tight matches (more cards), fouls committed/drawn. The referee matters much less than v1 assumed (v1 gave 50 %).

Usage: python3 tools/cards.py in.json out.json
in.json: list of {id, oH, oD, oA, lga?, ref_avg?, ref_n?,
  h_k, h_k5, h_ko, h_f?, h_fd?, a_k, a_k5, a_ko, a_f?, a_fd?, market?: {line: [over, under]}, btts?: [ja, nej]}
  *_k = cards the team gets per match (season, league+Europe), *_k5 = last 5,
  *_ko = cards its OPPONENTS get per match vs. them, *_f = fouls committed per match, *_fd = fouls drawn per match.
  If fouls are missing, the model without fouls is used.
"""
import json, math, os, sys
P = json.load(open(os.path.join(os.path.dirname(__file__), 'cards_params.json')))
LGA = 4.5          # league average cards per match (top-10 leagues); pass lga for other leagues if known
W_MODEL = 0.5      # blend with bet365 no-vig
# Live calibration 21/12: on 32 top-5 league matches (19-20/12) the model said 3.97 cards/match, Sofascore
# incidents showed 4.72 (all leagues under). Card-under picks hit 49 % vs 63 % expected. Scale until re-fitted.
# 24/12 re-check on 503 top-5 matches of 2026-27 (football-data.co.uk, rounds 6+): the model says 3.89 cards,
# the matches had 4.26 (Nov-Dec 3.91 vs 4.29), so the scale is 1.10, not 1.19 (32 matches was too few).
# A refit with this season's data (ewma team rates, recent league level, refs, fouls) was a bit better in the
# backtest, but on the 94 settled live Kort-Karl bets bet365's own price was more precise than every model version
# (Brier 0.189 vs 0.196 for this model and 0.210 for the refit; refit better in only 3 % of match bootstraps),
# and the more the model disagreed with bet365, the worse the bets did. So Kort-Karl keeps prob = bet365 no-vig;
# this model only gives the expected number of cards in the "why" text. Scripts: tools/backtest/kort_karl_2412/.
CAL = 1.10

def _lam(par, f):
    z = par['intercept']
    for c, mu, sd, b in zip(par['cols'], par['mu'], par['sd'], par['coef']):
        z += b * (f[c] - mu) / sd
    return math.exp(z)

def lambdas(m):
    inv = 1 / m['oH'] + 1 / m['oD'] + 1 / m['oA']
    sup = (1 / m['oH'] - 1 / m['oA']) / inv
    lga = m.get('lga') or LGA
    rn = min(m.get('ref_n') or 0, 60)
    ref_dev = ((rn * m['ref_avg'] + 8 * lga) / (rn + 8) - lga) if (m.get('ref_avg') and rn >= 3) else 0.0
    f = dict(h_k=m['h_k'], h_k5=m.get('h_k5', m['h_k']), a_k=m['a_k'], a_k5=m.get('a_k5', m['a_k']),
             h_ko=m['h_ko'], a_ko=m['a_ko'], lga=lga, ref_dev=ref_dev, sup=sup, close=1 - abs(sup),
             h_f=m.get('h_f'), a_f=m.get('a_f'), h_fd=m.get('h_fd'), a_fd=m.get('a_fd'))
    key = 'frispark' if all(f[k] is not None for k in ('h_f', 'a_f', 'h_fd', 'a_fd')) else 'styrke'
    p = P[key]
    return CAL * _lam(p['home'], f), CAL * _lam(p['away'], f), p['var_total'], p['var_team'], key

def nb_pmf(mean, var, kmax=25):
    if var <= 1.02:
        return [math.exp(-mean + k * math.log(mean) - math.lgamma(k + 1)) for k in range(kmax + 1)]
    r = mean / (var - 1); p = r / (r + mean)
    return [math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(p) + k * math.log(1 - p)) for k in range(kmax + 1)]

def p_over(mean, line, var):
    return sum(x for k, x in enumerate(nb_pmf(mean, var)) if k > line)

def player_prob(yellows, apps, team_lam=None, team_avg=None, ref_avg=None, fouls_per90=None):
    """Player yellow v2 (backtested, see tools/props.py). Team scaling did not help, so it is not used."""
    from props import yellow_prob
    return yellow_prob(yellows, apps, fouls_per90 if fouls_per90 is not None else 1.2)

def run(m):
    lh, la, vt, vm, key = lambdas(m)
    o = dict(id=m.get('id'), model=key, lam_h=round(lh, 2), lam_a=round(la, 2), lam_tot=round(lh + la, 2),
             lines={str(l): round(p_over(lh + la, l, vt), 4) for l in [2.5, 3.5, 4.5, 5.5, 6.5]},
             team={s: {str(l): round(p_over(x, l, vm), 4) for l in [0.5, 1.5, 2.5]} for s, x in (('h', lh), ('a', la))})
    o['begge_kort'] = round(p_over(lh, 0.5, vm) * p_over(la, 0.5, vm), 4)
    for line, (oo, ou) in (m.get('market') or {}).items():
        mo = (1 / oo) / (1 / oo + 1 / ou); pm = p_over(lh + la, float(line), vt)
        pb = W_MODEL * pm + (1 - W_MODEL) * mo
        o.setdefault('blend', {})[line] = dict(over=round(pb, 4), val_over=round(pb * oo - 1, 4), val_under=round((1 - pb) * ou - 1, 4))
    if m.get('btts'):
        j, n = m['btts']; mo = (1 / j) / (1 / j + 1 / n); pb = W_MODEL * o['begge_kort'] + (1 - W_MODEL) * mo
        o['blend_begge'] = dict(ja=round(pb, 4), val_ja=round(pb * j - 1, 4), val_nej=round((1 - pb) * n - 1, 4))
    return o

if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); json.dump([run(x) for x in d], open(sys.argv[2], 'w'), indent=1)
