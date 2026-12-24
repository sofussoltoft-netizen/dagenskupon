Kort-Karl re-check 24/12 (Frederik: "Du må gerne gøre det med kort Karl").
Data: football-data.co.uk 2021-22 to 2025-26 (10 leagues) + 2026-27 to 21/12 (E0, SP1, I1, D1, F1), in /tmp/kk/raw/<LG>_<season>.csv.
- feat.py: pre-match features (season and ewma team cards, provoked cards, fouls, league level, referee for E0).
- bt.py / bt2.py / bt3.py: backtest v2 (cards_params.json) vs refits, test on 2026-27; bt3 adds a rolling level correction.
- live.py: the 94 settled live Kort-Karl bets (17-21/12) vs bet365 price: bet365 Brier 0.189, v2 0.196, refit 0.210.
- novtryg.py: November 2026 football Tryg with goal and result legs (prices estimated from bet365 1X2 and O/U 2.5, 5 % margin).
Run with python3 -I from outside the data folder.
