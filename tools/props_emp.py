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
# 26/12 nat: samme måling på alle 5 store ligaer 2024-27 (Sofascore, 60.803 starter-kampe). Næsten som PL, mest 0-3 point lavere.
SOT5 = [(0.02, .076, .007, .000), (0.15, .161, .017, .002), (0.25, .204, .029, .004), (0.35, .255, .050, .007), (0.45, .330, .076, .009),
        (0.54, .370, .102, .023), (0.65, .439, .138, .031), (0.75, .486, .157, .040), (0.85, .501, .181, .048), (0.95, .546, .188, .052),
        (1.07, .583, .223, .067), (1.22, .599, .237, .078), (1.39, .645, .281, .101), (1.61, .694, .328, .122), (2.14, .816, .489, .232)]
TK5 = [(0.09, .119, .027, .006), (0.59, .504, .190, .063), (0.87, .601, .277, .101), (1.12, .665, .337, .140), (1.37, .716, .394, .182),
       (1.62, .751, .429, .207), (1.87, .778, .486, .259), (2.11, .798, .516, .287), (2.36, .832, .558, .311), (2.61, .862, .624, .368),
       (2.86, .870, .648, .413), (3.16, .873, .664, .430), (3.62, .889, .688, .502), (4.32, .925, .767, .568)]
TABLES = {'sot': SOT, 'tk': TK, 'sot5': SOT5, 'tk5': TK5}

def emp(kind, mu, k):
    """P(stat >= k) for a starter with expected rate mu (k = 1, 2, 3). Linear interpolation, flat beyond the ends.
    A small monotone fix: the curve never falls as mu rises. From 26/12 night: the lower of the PL table and the
    5-league table, so the cap never gets looser than before."""
    return min(_emp(kind, mu, k), _emp(kind + '5', mu, k))


def _emp(kind, mu, k):
    T = TABLES[kind]; col = k
    pts = []; best = 0
    for row in T:
        best = max(best, row[col]); pts.append((row[0], best))
    if mu <= pts[0][0]: return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if mu <= x1: return y0 + (y1 - y0) * (mu - x0) / (x1 - x0)
    return pts[-1][1]
