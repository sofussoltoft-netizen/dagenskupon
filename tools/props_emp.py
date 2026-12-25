"""Empirical player-prop rates (Premier League 2024-25 to 2026-27, Sofascore, starters only, n = 13,809 player-matches).
mu = player's season-to-date rate per 90 (>= 450 min before the match) x his average minutes per start / 90.
Measured 26/12: top shooters/tacklers regress strongly (mu 2.2 SOT -> only 79 % hit 1+, Poisson says 89 %).
Use as a CAP: prob = min(bet365 price without margin, emp(mu, k)). Never raises a probability.
"""
SOT = [(0.02, .080, .006, .001), (0.15, .171, .017, .000), (0.25, .202, .033, .003), (0.35, .270, .049, .009), (0.45, .337, .085, .007),
       (0.54, .380, .103, .026), (0.65, .464, .137, .030), (0.75, .511, .162, .040), (0.85, .536, .204, .057), (0.94, .570, .201, .052),
       (1.07, .595, .226, .061), (1.22, .585, .241, .065), (1.39, .658, .295, .109), (1.61, .699, .289, .072), (2.16, .790, .432, .210)]
TK = [(0.13, .159, .039, .009), (0.63, .515, .206, .076), (0.87, .570, .264, .089), (1.12, .660, .335, .131), (1.37, .717, .388, .174),
      (1.62, .748, .428, .213), (1.87, .776, .498, .251), (2.11, .814, .549, .300), (2.37, .852, .586, .341), (2.62, .878, .648, .386),
      (2.86, .863, .647, .433), (3.19, .903, .670, .444), (3.69, .891, .723, .533), (4.34, .942, .768, .652)]
TABLES = {'sot': SOT, 'tk': TK}

def emp(kind, mu, k):
    """P(stat >= k) for a starter with expected rate mu (k = 1, 2, 3). Linear interpolation, flat beyond the ends.
    A small monotone fix: the curve never falls as mu rises."""
    T = TABLES[kind]; col = k
    pts = []; best = 0
    for row in T:
        best = max(best, row[col]); pts.append((row[0], best))
    if mu <= pts[0][0]: return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if mu <= x1: return y0 + (y1 - y0) * (mu - x0) / (x1 - x0)
    return pts[-1][1]
