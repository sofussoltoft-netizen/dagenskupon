"""Kalibrering af botterne. Kør: python3 tools/calibrate.py  -> data/botstats.json
For hver bot (felt 'bot' i picks.json) over ALLE afgjorte spil (won/lost):
 n, ramt, forventet antal ramte (sum af prob), Brier-score, ROI pr. unit,
 CLV (gennemsnit af odds/closeOdds - 1, hvor closeOdds findes),
 og en foreslået modelvægt til Chef-Bent: bots der rammer over forventet og har positiv CLV får mere vægt.
"""
import json, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
picks = json.load(open(os.path.join(root, "data", "picks.json")))
MKT = {"Hjørnespark": "hjorne", "Kort": "kort", "Spillerkort": "kort", "Skud på mål": "skud", "Skud": "skud",
       "Tacklinger": "tackle", "Mål": "mal", "Begge hold scorer": "mal", "Kampresultat": "resultat", "Offside": "offside"}
stats = {}
for p in picks:
    if p.get("status") not in ("won", "lost"): continue
    b = p.get("bot") or MKT.get(p.get("mkt"), "chef")
    s = stats.setdefault(b, dict(n=0, won=0, exp=0.0, brier=0.0, units=0.0, clv_n=0, clv=0.0))
    y = 1 if p["status"] == "won" else 0; q = p["prob"] / 100
    s["n"] += 1; s["won"] += y; s["exp"] += q; s["brier"] += (q - y) ** 2
    s["units"] += (p["odds"] - 1) if y else -1
    if p.get("closeOdds"): s["clv_n"] += 1; s["clv"] += p["odds"] / p["closeOdds"] - 1
out = {}
for b, s in stats.items():
    n = s["n"]; clv = s["clv"] / s["clv_n"] if s["clv_n"] else None
    ratio = (s["won"] + 5) / (s["exp"] + 5)            # krympet: ramt vs forventet
    w = max(0.5, min(1.5, ratio * (1 + 2 * clv if clv is not None else 1)))
    out[b] = dict(n=n, won=s["won"], expected=round(s["exp"], 1), brier=round(s["brier"] / n, 3),
                  roi=round(s["units"] / n * 100, 1), clv=round(clv * 100, 1) if clv is not None else None,
                  weight=round(w, 2))
json.dump(out, open(os.path.join(root, "data", "botstats.json"), "w"), ensure_ascii=False, indent=1)
for b, v in sorted(out.items()): print(b, v)
