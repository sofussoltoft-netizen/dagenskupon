"""Kupon Klubben goal/result model (Resultat-Rikke, Mål-Mads, Lucky Lotte).

Input JSON (list of matches):
 {"match": "A – B", "elo_h": 1723, "elo_a": 1653,          # ClubElo (null = derive from market)
  "tot_h": 2.9, "tot_a": 2.4,                              # each team's goals per match (for+against), xG-blended
  "form_h": 4, "form_a": 38,                               # optional: form_adj(last 8 GD/game, season GD/game)
  "odds": {"1":1.45,"X":5.0,"2":5.75,"O25":1.44,"U25":2.7,"BY":1.61,"BN":2.2}}
Output: per match model probs, market (no-vig) probs, blended probs and value.
Method: Elo -> expected result; total goals from team stats blended 50/50 with the market total;
solve goal supremacy so the Dixon-Coles score matrix matches the Elo expectation; blend with market.
"""
import json, math, sys
HFA = 60          # Elo home advantage in Europe
RHO = -0.10       # Dixon-Coles low-score correction
W_MODEL = 0.1  # backtest 17/12 (13.604 kampe): every model weight > 0 made 1X2 and O/U 2.5 worse than bet365 no-vig; value bets lost 13-30 %

def pois(l, k): return math.exp(-l) * l**k / math.factorial(k)

def matrix(lh, la, n=11):
    P = [[pois(lh, i) * pois(la, j) for j in range(n)] for i in range(n)]
    P[0][0] *= 1 - lh*la*RHO; P[0][1] *= 1 + lh*RHO; P[1][0] *= 1 + la*RHO; P[1][1] *= 1 - RHO
    s = sum(map(sum, P)); return [[x/s for x in r] for r in P]

def probs(lh, la):
    P = matrix(lh, la); n = len(P)
    p1 = sum(P[i][j] for i in range(n) for j in range(n) if i > j)
    px = sum(P[i][i] for i in range(n)); p2 = 1 - p1 - px
    o25 = sum(P[i][j] for i in range(n) for j in range(n) if i + j >= 3)
    by = sum(P[i][j] for i in range(1, n) for j in range(1, n))
    return {"1": p1, "X": px, "2": p2, "O25": o25, "U25": 1 - o25, "BY": by, "BN": 1 - by,
            "1X": p1 + px, "X2": px + p2, "12": p1 + p2}

def split(total, sup):
    lh = max(0.05, (total + sup) / 2); la = max(0.05, (total - sup) / 2); return lh, la

def solve_sup(total, target_we):
    lo, hi = -4.0, 4.0
    for _ in range(60):
        mid = (lo + hi) / 2; p = probs(*split(total, mid)); we = p["1"] + 0.5 * p["X"]
        lo, hi = (mid, hi) if we < target_we else (lo, mid)
    return (lo + hi) / 2

def solve_total(target_o25, sup):
    lo, hi = 0.5, 7.0
    for _ in range(60):
        mid = (lo + hi) / 2; o = probs(*split(mid, sup))["O25"]
        lo, hi = (mid, hi) if o < target_o25 else (lo, mid)
    return (lo + hi) / 2

def form_adj(last_gd_per_game, season_gd_per_game, k=30, cap=60):
    """Recent form (last ~8 games goal difference per game) vs season average, in Elo points."""
    return max(-cap, min(cap, k * (last_gd_per_game - season_gd_per_game)))

def novig(*o):
    s = sum(1 / x for x in o); return [1 / x / s for x in o]

def run(m):
    od = m["odds"]; m1, mx, m2 = novig(od["1"], od["X"], od["2"])
    mkt_we = m1 + 0.5 * mx
    if m.get("elo_h") and m.get("elo_a"):
        # form: Elo points from recent form vs season (form_h/form_a, see form_adj), added to ClubElo
        eh = m["elo_h"] + m.get("form_h", 0); ea = m["elo_a"] + m.get("form_a", 0)
        we = 1 / (1 + 10 ** (-(eh - ea + HFA) / 400))
    else:
        we = mkt_we   # missing Elo: follow the market
    model_total = (m["tot_h"] + m["tot_a"]) / 2
    mo, mu = novig(od["O25"], od["U25"])
    sup_mkt = solve_sup(2.7, mkt_we)
    mkt_total = solve_total(mo, sup_mkt)
    total = 0.5 * model_total + 0.5 * mkt_total
    sup = solve_sup(total, we)
    lh, la = split(total, sup); mp = probs(lh, la)
    mk = {"1": m1, "X": mx, "2": m2, "O25": mo, "U25": mu}
    if "BY" in od: mk["BY"], mk["BN"] = novig(od["BY"], od["BN"])
    out = {}
    for k, o in od.items():
        if k not in mk: continue
        p = W_MODEL * mp[k] + (1 - W_MODEL) * mk[k]
        out[k] = dict(odds=o, model=round(mp[k]*100, 1), market=round(mk[k]*100, 1), prob=round(p*100, 1), value=round((p*o-1)*100, 1))
    return dict(match=m["match"], lh=round(lh, 2), la=round(la, 2), we_elo=round(we, 3), we_mkt=round(mkt_we, 3), markets=out)

if __name__ == "__main__":
    data = json.load(open(sys.argv[1])); res = [run(m) for m in data]
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    for r in res:
        best = sorted(r["markets"].items(), key=lambda kv: -kv[1]["value"])[:3]
        print(r["match"][:30].ljust(30), r["lh"], r["la"], "elo", r["we_elo"], "mkt", r["we_mkt"], " | ",
              "  ".join(f'{k} {v["prob"]}% @{v["odds"]} {v["value"]:+}%' for k, v in best))
