"""NBA-features til Kupon Klubbens NBA-bots (22/12).
Indlæser ESPN-boxscores (sportsdataverse player_box_{sæson}.parquet) og bygger,
for hver spillerkamp, de tal der var kendt FØR kampen (ingen lækage):
minutter (sæson, EWMA, sidste 10), tal pr. minut (sæson, sidste 10, sidste sæson),
modstanderens tilladte tal, hjemme/ude og hviledage.
"""
import numpy as np, pandas as pd

STATS = ['points', 'rebounds', 'assists', 'threes', 'steals', 'blocks']
RAW = {'threes': 'three_point_field_goals_made'}


def load(dirpath, seasons):
    d = pd.concat([pd.read_parquet(f'{dirpath}/player_box_{y}.parquet') for y in seasons], ignore_index=True)
    d = d[d.season_type.isin([2, 3])].copy()
    for s in STATS:
        d[s] = d[RAW.get(s, s)].astype(float)
    d['minutes'] = d['minutes'].fillna(0).astype(float)
    d['played'] = (d['minutes'] > 0) & (~d['did_not_play'].fillna(False).astype(bool))
    d['ts'] = pd.to_datetime(d['game_date_time'], utc=True)
    d['gdate'] = pd.to_datetime(d['game_date'])
    d['home'] = (d['home_away'] == 'home').astype(int)
    d['starter'] = d['starter'].fillna(False).astype(bool)
    return d


def team_context(d):
    """Pr. hold og kamp: hvad modstanderen har tilladt i sæsonen indtil da (pr. kamp), ligagennemsnit, hviledage."""
    g = d[d.played].groupby(['season', 'game_id', 'team_id', 'opponent_team_id', 'gdate'], as_index=False)[STATS].sum()
    # tilladt af holdet = modstanderens totaler i kampen
    allowed = g.rename(columns={'team_id': 'opp', 'opponent_team_id': 'team_id'})
    allowed = allowed.rename(columns={'opp': 'opponent_team_id'})
    allowed = allowed.rename(columns={s: 'al_' + s for s in STATS})
    allowed = allowed.sort_values(['season', 'team_id', 'gdate'])
    for s in STATS:
        allowed['alc_' + s] = allowed.groupby(['season', 'team_id'])['al_' + s].transform(lambda x: x.shift().expanding().mean())
    allowed['al_n'] = allowed.groupby(['season', 'team_id']).cumcount()
    # ligasnit til dato (pr. hold pr. kamp)
    lg = g.sort_values('gdate')
    lgm = {}
    for s in STATS:
        lg['cum_' + s] = lg.groupby('season')[s].transform(lambda x: x.shift().expanding().mean())
    lgd = lg.groupby(['season', 'gdate'])[[f'cum_{s}' for s in STATS]].first().reset_index()
    # hviledage pr. hold
    tg = d.groupby(['season', 'team_id', 'gdate'], as_index=False).size().sort_values(['season', 'team_id', 'gdate'])
    tg['rest'] = tg.groupby(['season', 'team_id'])['gdate'].diff().dt.days
    # opponent defense per game for the player's opponent
    opp = allowed[['season', 'game_id', 'team_id', 'al_n'] + [f'alc_{s}' for s in STATS]].rename(columns={'team_id': 'opponent_team_id'})
    return opp, lgd, tg[['season', 'team_id', 'gdate', 'rest']]


def player_features(d, alpha=0.25):
    opp, lgd, rest = team_context(d)
    p = d[d.played].sort_values(['athlete_id', 'ts']).copy()
    grp = p.groupby(['athlete_id', 'season'])
    p['gp'] = grp.cumcount()
    p['min_cum'] = grp['minutes'].transform(lambda x: x.shift().fillna(0).cumsum())
    p['min_ewm'] = grp['minutes'].transform(lambda x: x.shift().ewm(alpha=alpha).mean())
    p['min_l10'] = grp['minutes'].transform(lambda x: x.shift().rolling(10, min_periods=1).sum())
    p['gp_l10'] = grp['minutes'].transform(lambda x: x.shift().rolling(10, min_periods=1).count())
    p['start_l5'] = grp['starter'].transform(lambda x: x.astype(float).shift().rolling(5, min_periods=1).mean())
    for s in STATS:
        p[f'{s}_cum'] = grp[s].transform(lambda x: x.shift().fillna(0).cumsum())
        p[f'{s}_l10'] = grp[s].transform(lambda x: x.shift().rolling(10, min_periods=1).sum())
        p[f'{s}_l5'] = grp[s].transform(lambda x: x.shift().rolling(5, min_periods=1).mean())
    # sidste sæson (totaler)
    prev = p.groupby(['athlete_id', 'season'])[['minutes'] + STATS].sum().reset_index()
    prev['gp_prev'] = p.groupby(['athlete_id', 'season']).size().values
    prev['season'] = prev['season'] + 1
    prev = prev.rename(columns={'minutes': 'min_prev', **{s: f'{s}_prev' for s in STATS}})
    p = p.merge(prev, on=['athlete_id', 'season'], how='left')
    p = p.merge(opp, on=['season', 'game_id', 'opponent_team_id'], how='left')
    p = p.merge(lgd, on=['season', 'gdate'], how='left')
    p = p.merge(rest, on=['season', 'team_id', 'gdate'], how='left')
    return p
