"""Bremser (kun nedad) til før-kamp-tjekket. Målt 26/12.

ODDSBEVÆGELSE: bet365's åbnings- og lukkeodds på 81.803 spil (1X2 og over/under 2,5, 10 ligaer 2021-26,
football-data.co.uk). Sikre spil (60-95 % uden margin) hvis odds steg 5 % eller mere fra aften til kampstart
vandt 62,9 %, mens aftenprisen sagde 66,5 % (n = 1.234). Steg oddsen 12 % eller mere: 1X2 55 % mod 67 %,
mål 47 % mod 64 %. Lukkeprisen ramte rigtigt (61,4 %). Faldende odds hævede træfprocenten, men den regel
bruger vi ikke (kun bremser).
Regel: steg bet365-oddsen mindst 5 % siden aftenkørslen, så prob = min(prob, prob x gammel odds / ny odds).
"""

DRIFT_MIN = 0.05

# SKADEBREMSER PR. LIGA (målt 26/12 på 5 ligaer x 3 sæsoner, 4.247 kampe, Sofascore-spillerdata + lukkeodds).
# (hjørne, mål): hjørne = CORN_MISS i lambda x (1 - CORN_MISS x min(ATT, 0,5)) for holdets hjørnespark-over;
# mål = GOAL_MISS i logit(p) - GOAL_MISS x min(XG, 0,4) for mål-over. Kun bremser; under-spil røres ikke.
# Hjørnespark pr. andel manglende angrebsaktioner: PL -1,39 (t -1,8), Bundesliga -1,51 (t -1,5), begge negative i alle
# 3 sæsoner; Serie A -0,60 (t -0,7, blandet); La Liga +0,68 og Ligue 1 +0,43 (ingen effekt); alle 5: -0,50 (t -1,3).
# Over 2,5 mål pr. andel manglende xG: PL -0,31 (t -2,3), Serie A -0,28 (t -2,0), begge negative i alle 3 sæsoner;
# Bundesliga -0,04, La Liga +0,03, Ligue 1 +0,10 (ingen effekt); alle 5: -0,12 (t -1,8).
# Europa-turneringer bruger det samlede tal for alle 5 ligaer.
MISS = {
    'Premier League': (0.25, 1.0),
    'Bundesliga': (0.25, 0.0),
    'Serie A': (0.10, 1.0),
    'La Liga': (0.0, 0.0),
    'Ligue 1': (0.0, 0.0),
    'Champions League': (0.10, 0.4),
    'Europa League': (0.10, 0.4),
    'Conference League': (0.10, 0.4),
}


def miss(league):
    """(CORN_MISS, GOAL_MISS) for ligaen. Ukendt liga: de samlede 5-liga-tal."""
    return MISS.get(league, (0.10, 0.4))


def dk(x, n=2):
    return f"{x:.{n}f}".replace('.', ',')


def drift_brake(prob, old_odds, new_odds):
    """prob i procent. Returnerer (ny prob i procent, dansk why-sætning eller '')."""
    if not old_odds or not new_odds or new_odds < old_odds * (1 + DRIFT_MIN):
        return prob, ''
    new = round(min(prob, prob * old_odds / new_odds), 1)
    pct = round((new_odds / old_odds - 1) * 100)
    why = (f"Oddsen er steget fra {dk(old_odds)} til {dk(new_odds)} (+{pct} %) siden i går aftes. "
           f"Det betyder ofte nyt om holdet, så chancen er sat ned til {dk(new, 1)} % (testet på 81.803 bet365-spil).")
    return new, why


if __name__ == '__main__':
    print(miss('Premier League'), miss('La Liga'))
    print(drift_brake(80.0, 1.20, 1.30))
    print(drift_brake(80.0, 1.20, 1.22))
