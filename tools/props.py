"""Skarpe Søren v2 + player yellow v2. Backtested on 760 matches (Premier League + LaLiga 2025/26,
12,350 starter player-matches from Sofascore).
SOT 1+: log-loss v1 0.636 -> 0.520; SOT 2+: 0.218 -> 0.205. v1 was overconfident at the top
(said 84 % -> hit 69 %, said 74 % -> 67 %). Last-5 hit rate alone is worse than the season rate.
Yellow: log-loss 0.474 -> 0.452; v1 said 32 % -> hit 25 %. Team card scaling did not help (dropped).
Note: the few constants were tuned on the same matches, so real-world gain may be a bit smaller.
"""
import math
POS_SOT90 = {'D': 0.154, 'M': 0.445, 'F': 0.950}
W_SHRINK = 15

def _pois_ge(lam, k):
    return 1 - sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k))

def sot_prob(sot, minutes, apps, pos, exp_min, k=1, opp_conc=None, lg_conc=None, home=True):
    """sot/minutes/apps: player's season totals (league+Europe). pos: D/M/F. exp_min: avg minutes of last 5 starts.
    opp_conc: opponent's SOT conceded per match; lg_conc: league average per team per match."""
    rate = sot / minutes * 90 if minutes else 0
    base = POS_SOT90.get(pos, 0.45)
    s = (rate * apps + base * W_SHRINK) / (apps + W_SHRINK)
    adj = math.sqrt(opp_conc / lg_conc) if (opp_conc and lg_conc) else 1.0
    lam = s * exp_min / 90 * adj * (1.06 if home else 0.94)
    return _pois_ge(lam, k)

def yellow_prob(yellows, apps, fouls_per90):
    rate = (yellows + 0.45) / (apps + 3)
    return 1 - math.exp(-(0.07 + 0.75 * (0.5 * rate + 0.5 * fouls_per90 * 0.13)))

if __name__ == '__main__':
    print(round(sot_prob(30, 2400, 28, 'F', 80, 1, 4.8, 4.3), 3), round(yellow_prob(6, 15, 1.8), 3))
