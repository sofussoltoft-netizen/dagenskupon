"""Rolle-tjek: spillerens minutter i kampe med nattens faste holdkammerater (23/12, Frederiks ønske).
Problem fundet 23/12: modellen gav ekstra minutter, når en holdkammerat var ude i nat, men skar ikke ned,
når en stjerne var tilbage. Fx Quentin Grimes startede kun, når Doncic manglede; med Doncic på banen
ramte han 10+ PRA i 9 af 16 kampe, mens modellen sagde 91 %.

Faste holdkammerater (K) = spillere med mindst REG minutter i snit i holdets seneste 15 kampe (DNP tæller 0),
som spiller i den aktuelle kamp (backtest: spillede faktisk; live: ikke meldt ude eller tvivlsom).
Kontekst-kampe = spillerens tidligere kampe i sæsonen for holdet, hvor alle i K spillede.
ctx_feats giver pr. spillerkamp: n_ctx, ctx_mean, ctx_ewm (minutter), og spillerens sidste kamp (min, fejl, margin, starter).
"""
import numpy as np, pandas as pd

REG = 24.0
ALPHA = 0.25


def _ewm(x, a=ALPHA):
    if len(x) == 0: return np.nan
    w = (1 - a) ** np.arange(len(x))[::-1]
    return float(np.sum(w * x) / np.sum(w))


STATS = ['points', 'rebounds', 'assists', 'threes', 'steals', 'blocks']


def team_mats(d):
    """Pr. (sæson, hold): kampliste sorteret efter tid, minutmatrix [kamp, spiller] og en matrix pr. stat (i SM)."""
    out = {}
    for (se, tm), g in d.groupby(['season', 'team_id']):
        games = g.drop_duplicates('game_id').sort_values('ts')['game_id'].tolist()
        players = sorted(g.athlete_id.unique())
        gi = {x: i for i, x in enumerate(games)}; pi = {x: i for i, x in enumerate(players)}
        M = np.zeros((len(games), len(players)))
        SM = {s: np.zeros((len(games), len(players))) for s in STATS}
        gp = g[g.played]
        gr, pr = gp.game_id.map(gi).values, gp.athlete_id.map(pi).values
        M[gr, pr] = gp.minutes.values
        for s_ in STATS: SM[s_][gr, pr] = gp[s_].fillna(0).values
        out[(se, tm)] = (games, players, gi, pi, M, SM)
    return out


def regulars(M, t):
    lo = max(0, t - 15)
    if t - lo < 5: return np.array([], int)
    return np.where(M[lo:t].mean(axis=0) >= REG)[0]


def ctx_one(M, t, i, plays, SM=None):
    """M: minutmatrix, t: index for kampen (eller len(M) for i nat), i: spillerindex, plays: bool-array (hvem spiller i kampen).
    Med SM gives også (stat-sum i kontekst, minutsum i kontekst, stat-sum alle, minutsum alle) pr. stat."""
    K = [j for j in regulars(M, t) if j != i and plays[j]]
    prior = np.where(M[:t, i] > 0)[0]
    if len(prior) == 0: return 0, np.nan, np.nan, K, {}
    ok = prior[(M[prior][:, K] > 0).all(axis=1)] if K else prior
    x = M[ok, i]
    sums = {}
    if SM is not None:
        for s_ in STATS: sums[s_] = (SM[s_][ok, i].sum(), x.sum(), SM[s_][prior, i].sum(), M[prior, i].sum())
    return len(ok), (float(x.mean()) if len(x) else np.nan), _ewm(x), K, sums


def backtest_feats(d):
    """For alle spillerkampe i d: kontekst ud fra hvem der faktisk spillede (ingen lækage af minutter i selve kampen)."""
    mats = team_mats(d)
    rows = []
    for (se, tm), (games, players, gi, pi, M, SM) in mats.items():
        for t, g in enumerate(games):
            plays = M[t] > 0
            for i in np.where(plays)[0]:
                n, mean, ewm, K, sm = ctx_one(M, t, i, plays, SM)
                rows.append([g, players[i], n, mean, ewm, len(K)] + [v for s_ in STATS for v in (sm[s_] if sm else (0, 0, 0, 0))])
    cols = ['game_id', 'athlete_id', 'n_ctx', 'ctx_mean', 'ctx_ewm', 'n_key'] + [f'{s_}_{c}' for s_ in STATS for c in ('cs', 'cm', 'as', 'am')]
    return pd.DataFrame(rows, columns=cols)


def adjust_minutes(m_hat, n_ctx, ctx_mean, ctx_ewm, a, k):
    """Bland modellens minutter med minutterne i kontekst-kampe (vægt n/(n+k))."""
    m_ctx = np.where(np.isnan(ctx_ewm), m_hat, a * np.nan_to_num(ctx_ewm) + (1 - a) * np.nan_to_num(ctx_mean))
    w = n_ctx / (n_ctx + k)
    return (1 - w) * m_hat + w * m_ctx


K_R = 300  # backtest 23/12: tal pr. minut i kontekst-kampe krympet med 300 minutter (Brier bedre i både 2025-26 og 2026-27)
K_CTX = 10  # backtest 23/12: bedste vægt på begge sæsoner (2026-27, kampe hvor konteksten afviger 3+ min: MSE 44,8 -> 41,8, bias -2,2 -> -0,4 min)


def live_ctx(cur, rows, absent, normf):
    """I nat: for hver række (athlete_id, team_id) i rows giver den n_ctx, ctx_mean, ctx_ewm, navne på faste holdkammerater,
    og info om spillerens sidste kamp. absent = normaliserede navne meldt ude eller tvivlsomme i nat."""
    mats = {tm: v for (se, tm), v in team_mats(cur).items()}
    names = cur.drop_duplicates('athlete_id').set_index('athlete_id')['athlete_display_name'].to_dict()
    out = []
    for r in rows.itertuples():
        info = dict(n_ctx=0, ctx_mean=np.nan, ctx_ewm=np.nan, key=[], ret=[], sums={})
        if r.team_id in mats:
            games, players, gi, pi, M, SM = mats[r.team_id]
            if r.athlete_id in pi:
                i = pi[r.athlete_id]; t = len(games)
                plays = np.array([normf(names.get(a, '')) not in absent for a in players])
                n, mean, ewm, K, sm = ctx_one(M, t, i, plays, SM)
                info.update(n_ctx=n, ctx_mean=mean, ctx_ewm=ewm, key=[names[players[j]] for j in K], sums=sm)
                prior = np.where(M[:, i] > 0)[0]
                if len(prior) >= 2:  # faste holdkammerater, der var tilbage i hans sidste kamp efter at have manglet i kampen før
                    a, b = prior[-1], prior[-2]
                    info['ret'] = [names[players[j]] for j in K if M[a, j] > 0 and M[b, j] == 0]
        out.append(info)
    return out


def last_game(cur, athlete_id, team_id):
    g = cur[(cur.athlete_id == athlete_id) & (cur.team_id == team_id) & cur.played].sort_values('ts')
    if g.empty: return None
    x = g.iloc[-1]
    prev_start = bool(g.iloc[-2].starter) if len(g) >= 2 else None
    return dict(minutes=float(x.minutes), fouls=float(x.get('fouls', 0) or 0), starter=bool(x.starter), prev_start=prev_start,
                margin=float(x.team_score - x.opponent_team_score), date=str(x.game_date)[:10], mpg=float(g.minutes.mean()),
                row=x)


def low_reason(lg, ctx, stat_parts, k, word, dk1):
    """Fast tjek (Frederik 23/12): var sidste kamp under linjen, hvad skyldtes det? Giver (tekst, uforklaret)."""
    if lg is None: return '', False
    v = sum(float(lg['row'][b]) for b in stat_parts)
    if v >= k: return '', False
    lowmin = lg['minutes'] < 0.75 * lg['mpg']
    base = f"Sidste kamp gav kun {dk1(v).replace(',0', '')} {word} på {lg['minutes']:.0f} minutter (normalt {lg['mpg']:.0f}). "
    if not lowmin:
        return base + "Han spillede normal tid, så det var bare en svag aften og ikke en skade eller mindre rolle. Den slags kan få bet365's pris til at overreagere. ", False
    why = []
    if abs(lg['margin']) >= 20: why.append(f"kampen blev afgjort tidligt ({'vundet' if lg['margin'] > 0 else 'tabt'} med {abs(lg['margin']):.0f}), så de faste spillere sad ude til sidst")
    if lg['fouls'] >= 5: why.append(f"han havde fejlproblemer ({lg['fouls']:.0f} fejl)")
    if lg['prev_start'] and not lg['starter']: why.append('han kom fra bænken efter at have startet kampen før')
    if ctx['ret']: why.append(f"{', '.join(ctx['ret'])} var tilbage på banen")
    if why: return base + 'Årsag: ' + ' og '.join(why) + '. ', False
    return base + "Vi kan ikke se en forklaring (ingen stor sejr eller nederlag, ingen fejlproblemer, samme rolle), og han står ikke på skadelisten. Det kan være en lille skade, så spillet kan ikke blive dagens sikre spil. ", True


def rate_factor(sums, s, kr):
    """Tal pr. minut i kontekst-kampe mod alle kampe, krympet mod 1 med kr minutter."""
    if not sums or s not in sums: return 1.0
    cs, cm, as_, am = sums[s]
    if am <= 0 or as_ <= 0: return 1.0
    r_all = as_ / am
    return float(((cs + kr * r_all) / (cm + kr)) / r_all)
