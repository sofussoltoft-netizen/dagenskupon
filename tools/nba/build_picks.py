"""Byg NBA-spil til Kupon Klubben ud fra bet365's NBA-tabeller (22/12).
Brug: python3 -I tools/nba/build_picks.py <parquet-mappe> <bet365-mappe> [--injuries fil] [--games fil] [--alt-hc fil] [--alt-tot fil] [--write data/picks.json] [--lines data/lines/nba-<dato>.json]
bet365-mappen har én fil pr. marked (point.txt, rebounds.txt, assists.txt, threes.txt, pra.txt, pr.txt, pa.txt, ra.txt (assists & rebounds), steals.txt, blocks.txt, sb.txt (steals & blocks)):
  kamp#kamp...; kamp = "TOR Raptors @ WAS Wizards~Ons 23 dec 01:10~række;række"; række = "Navn|last5 (a.b.c.d.e)|k:odds,k:odds".
Skadeliste (valgfri): én linje pr. spiller "Navn|status|Hold" (status out/doubtful/questionable). De får ingen spil.
Kamplinjer (valgfri, --games fil): kamp#kamp; kamp = "Ons 23 dec|01:10|TOR Raptors|WAS Wizards|+1.5:1.86|-1.5:1.96|O 220.5:1.86|U 220.5:1.95|1.92|1.89"
  (ude-hold først, som bet365 viser dem: handicap ude/hjemme, total over/under, vinder ude/hjemme).
"""
import sys, os, re, json, unicodedata, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M, features as F, context as C

MK = {  # fil -> (stat, bot, markedsnavn hos bet365, ord i spillet)
    'point': ('points', 'point', 'Point', 'point'), 'rebounds': ('rebounds', 'rebound', 'Rebounds', 'rebounds'),
    'assists': ('assists', 'assist', 'Assists', 'assists'), 'threes': ('threes', 'trepoint', '3-point scoret', 'trepoint'),
    'pra': ('pra', 'combo', 'Point, assists & rebounds', 'point, assists & rebounds'), 'pr': ('pr', 'combo', 'Point & rebounds', 'point & rebounds'),
    'pa': ('pa', 'combo', 'Point & assists', 'point & assists'), 'ra': ('ra', 'combo', 'Assists & rebounds', 'assists & rebounds'),
    'steals': ('steals', 'forsvar', 'Steals', 'steals'),
    'blocks': ('blocks', 'forsvar', 'Blocks', 'blocks'),
    'sb': ('sb', 'forsvar', 'Steals & blocks', 'steals & blocks')}
DA_MON = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'maj': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'okt': 10, 'nov': 11, 'dec': 12}
MARGIN = 1.12   # bet365s avance på ensidede NBA-spillerspil: målt live 25/12 på 1.741 afgjorte spil (odds 1,10-1,35 ramte 11-12 % sjældnere end 1/odds); 1,06 gjorde de sikre spil 3-5 point for optimistiske
GL = {'spread': ('handicap', 'Handicap', 'Handicap-Hans'), 'total': ('total', 'Kamptotal', 'Total-Tine'),
      'ml': ('vinder', 'Vinder (inkl. forlænget spilletid)', 'Vinder-Vera')}


DOUBT_MIN = 20


def set_doubt(p, names):
    """Markér et spil som usikkert, når det afhænger af en vigtig tvivlsom spiller (core.js holder det ude af de 3 sikreste, Tryg og Balance)."""
    if not names: return
    p['doubt'] = ', '.join(names)
    p['why'] += (f" Usikkert: {' og '.join(names)} er meldt tvivlsom{'me' if len(names) > 1 else ''}, og spillet afhænger af, om "
                 f"{'de' if len(names) > 1 else 'han'} spiller. Derfor kommer det ikke med blandt de 3 sikreste, på Tryg eller på Balance.")


def game_lines(path, year, inj_team):
    """Kamplinjer: chancen er bet365's egen pris uden avance (ingen model slår bet365 på hovedmarkederne, jf. fodbold-testen)."""
    picks = []
    for g in filter(None, open(path).read().strip().split('#')):
        day, tm, a, h, sa, sh, ov, un, ma, mh = g.split('|')
        away, home = ' '.join(a.split()[1:]), ' '.join(h.split()[1:])
        t, night, usd = kickoff(f'{day} {tm}', year)
        match = f'{away} @ {home}'
        inj = '; '.join(f"{tn} mangler {', '.join(inj_team[tn])}" for tn in (away, home) if inj_team.get(tn))
        base = dict(date=str(usd), league='NBA', match=match, time=t.strftime('%H:%M'), night=bool(night), ts=int(t.timestamp() * 1000),
                    conf='Mellem', status='open', pick=False, value=False)
        sides = {'spread': ((f'{away} {sa.split(":")[0]}', float(sa.split(':')[1])), (f'{home} {sh.split(":")[0]}', float(sh.split(':')[1]))),
                 'total': ((f'Over {ov.split(":")[0][2:]} point', float(ov.split(':')[1])), (f'Under {un.split(":")[0][2:]} point', float(un.split(':')[1]))),
                 'ml': ((f'{away} vinder', float(ma)), (f'{home} vinder', float(mh)))}
        for kind, ((s1, o1), (s2, o2)) in sides.items():
            q1, q2 = 1 / o1, 1 / o2
            for sel, o, p, so, oo in ((s1, o1, q1 / (q1 + q2), s2, o2), (s2, o2, q2 / (q1 + q2), s1, o1)):
                mk, lk = keep(p, o)
                if not (mk or lk): continue
                bot, mkt, bname = GL[kind]
                why = (f"bet365 giver {sel} til {o:.2f} og {so} til {oo:.2f}. Uden bet365's avance svarer det til {100 * p:.0f} % for {sel}. "
                       f"Kamplinjer i NBA er meget præcist prissat, så {bname} bruger bet365's egen chance i stedet for at gætte bedre end markedet. "
                       + (f"Skader: {inj}." if inj else ''))
                pid = re.sub(r'[^a-z0-9]+', '-', f'{usd}-nba-{away}-{home}-{kind}-{sel}'.lower())
                picks.append(dict(base, id=pid, bot=bot, mkt=mkt, sel=sel, odds=o, prob=round(100 * p, 1), model=round(100 * p, 1), why=why, _main=mk))
    return picks


def alt_lines(path, kind, year, inj_team):
    """Alternative handicap-/totallinjer (23/12). Fil: kamp#kamp; kamp = "titel~tid~Etiket|linje:odds,...~Etiket|linje:odds,..."
    Handicap: etiketterne er holdene (ude først), og linje L for ude-holdet parres med -L for hjemmeholdet.
    Total: etiketterne er Over og Under, og samme linje parres. Chancen er bet365's pris uden avance (som hovedlinjerne)."""
    picks = []
    if not path or not os.path.exists(path): return picks
    bot, mkt, bname = ('handicap', 'Alternativt handicap', 'Handicap-Hans') if kind == 'hc' else ('total', 'Alternativ kamptotal', 'Total-Tine')
    for g in filter(None, open(path).read().strip().split('#')):
        title, when, *secs = g.split('~')
        a, h = [' '.join(x.strip().split()[1:]) for x in title.split('@')]
        t, night, usd = kickoff(when, year)
        match = f'{a} @ {h}'
        S = []
        for sec in secs:
            lab, lst = sec.split('|', 1)
            S.append((lab.strip(), {ln: float(o) for ln, o in (kv.split(':') for kv in lst.split(',') if kv)}))
        if len(S) != 2: continue
        (l1, d1), (l2, d2) = S
        inj = '; '.join(f"{tn} mangler {', '.join(inj_team[tn])}" for tn in (a, h) if inj_team.get(tn))
        base = dict(date=str(usd), league='NBA', match=match, time=t.strftime('%H:%M'), night=bool(night), ts=int(t.timestamp() * 1000),
                    conf='Mellem', status='open', pick=False, value=False)
        for ln, o in d1.items():
            if kind == 'hc':
                opp = ('-' + ln[1:]) if ln.startswith('+') else ('+' + ln[1:])
                if opp not in d2: continue
                sides = ((f'{a} {ln}', o, f'{h} {opp}', d2[opp]), (f'{h} {opp}', d2[opp], f'{a} {ln}', o))
            else:
                if ln not in d2: continue
                n1, n2 = ('Over', 'Under') if l1.lower().startswith('o') else ('Under', 'Over')
                sides = ((f'{n1} {ln} point', o, f'{n2} {ln} point', d2[ln]), (f'{n2} {ln} point', d2[ln], f'{n1} {ln} point', o))
            for sel, oo, osel, ooo in sides:
                q1, q2 = 1 / oo, 1 / ooo; p = q1 / (q1 + q2)
                mk, lk = keep(p, oo)
                if not (mk or lk): continue
                why = (f"bet365 giver {sel} til {oo:.2f} og {osel} til {ooo:.2f}. Uden bet365's avance svarer det til {100 * p:.0f} % for {sel}. "
                       f"Alternative linjer er prissat ud fra samme kampmarked, så {bname} bruger bet365's egen chance i stedet for at gætte bedre end markedet. "
                       + (f"Skader: {inj}." if inj else ''))
                pid = re.sub(r'[^a-z0-9]+', '-', (f'{usd}-nba-{a}-{h}-alt{kind}-' + sel.replace('+', 'plus').replace('-', 'minus')).lower())
                picks.append(dict(base, id=pid, bot=bot, mkt=mkt, sel=sel, odds=oo, prob=round(100 * p, 1), model=round(100 * p, 1), why=why, _main=mk))
    return picks


LINES = False   # --lines: gem også ALLE læste linjer (odds 1,15-3,50, chance mindst 10 %) til Lucky Lotte (Frederik 25/12)
def keep(p, o):
    """(hovedliste, linjefil): hovedlisten er de sikre spil (mindst 60 %, odds 1,15-2,20); linjefilen tager alt, siden kan bruge."""
    return (p >= 0.60 and 1.15 <= o <= 2.20), (LINES and p >= 0.10 and 1.15 <= o <= 3.50)


W_MODEL = 0.5   # chance = halvt model, halvt bet365 (uden avance), indtil NBA-bottene har vist sig live
RET = [(1, 2, 0.91), (3, 6, 0.90), (7, 999, 0.86)]  # backtest 22/12: 1. kamp efter fravær giver 9-14 % færre point end ventet (2. kamp normal)
W_MODEL_HI = 0.25  # 25/12: når modellen er mere optimistisk end bet365, ramte 240 live-spil kun 62,5 % mod 74 % sagt -> stol mest på bet365 dér
RISK = {'msd': -0.077, 'team5_9': -0.062, 'team0_4': -0.033, 'rest4': -0.088, 'mpg36': -0.117}  # 25/12: logit-justeringer fittet samlet på 40.000 spil i sikker-zonen 2026-27 (alle pegede samme vej i okt-nov og december)
LOWMIN = 20  # 25/12: bænkspillere med under 20 forventede minutter ramte 53 % mod 69 % sagt (75 live-spil) -> ikke på de sikre kuponer
F_ABSENT = 0.2  # backtest 22/12: spillere får ca. 20 % af de minutter, nye skadede holdkammerater efterlader (+2 min ved 40+ min savnet)


def blow_weights(spread, B):
    """Udblæsningsrisiko (25/12): sandsynlighed for hver endelig pointforskel (|margin| i B['edges']-spand), når margin ~ N(handicap, sigma)."""
    from scipy.stats import norm as N_
    e, sg, s = B['edges'], B['sigma'], abs(spread)
    w = []
    for a, b in zip(e[:-1], e[1:]):
        lo, hi = a - 0.5, b - 0.5
        if a == 0: w.append(N_.cdf((hi - s) / sg) - N_.cdf((-hi - s) / sg))
        else: w.append(N_.cdf((hi - s) / sg) - N_.cdf((lo - s) / sg) + N_.cdf((-lo - s) / sg) - N_.cdf((-hi - s) / sg))
    w = np.array(w); return w / w.sum()


def blow_p(stat, k, mus_i, mins_i, spread, prm):
    """Chance for k+ som blanding over kampens mulige pointforskelle: stjerner spiller færre minutter, når kampen bliver skæv,
    og lidt flere i tætte kampe (3 sæsoners data: 30+ min-spillere -7 til -13 % ved 20+ point, +5 % ved 0-9 point)."""
    B = prm['blow']; role = '30+' if mins_i >= 30 else '24-30' if mins_i >= 24 else '<24'
    base = M.COMBOS.get(stat, [stat]); tot = sum(mus_i[b] for b in base)
    r = np.array([sum(mus_i[b] * B['ratio'][b][role][j] for b in base) / max(tot, 1e-6) for j in range(len(B['edges']) - 1)])
    w = blow_weights(spread, B)
    return float(np.sum(w * M.p_atleast(stat, k, tot * r, prm['dist'][stat])))


def blow_txt(sp, mi, p0, p1, dk1):
    """Forklaring af udblæsningsjusteringen (p0 = før, p1 = efter, begge før rolle-kalibreringen)."""
    fra = f"fra {100 * p0:.0f} % til {100 * p1:.0f} %"
    tat = abs(sp) < 6
    if mi >= 24:
        if p1 < p0: return f"bet365 venter en forskel på ca. {dk1(abs(sp))} point, og når en kamp bliver skæv, sidder de faste spillere ude i 4. quarter, så modellens chance er sat ned {fra} (udblæsningsrisiko). "
        return f"bet365 venter en tæt kamp (ca. {dk1(abs(sp))} point), og i tætte kampe spiller de faste spillere lidt mere, så modellens chance er sat op {fra}. "
    if p1 < p0: return f"bet365 venter en {'tæt' if tat else 'ret tæt'} kamp (ca. {dk1(abs(sp))} point), og i tætte kampe får bænkspillerne færre minutter, så modellens chance er sat ned {fra}. "
    return f"bet365 venter en forskel på ca. {dk1(abs(sp))} point, og i skæve kampe får bænkspillerne flere minutter, så modellens chance er sat op {fra}. "


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[^a-z ]", '', s.replace('-', ' '))
    return ' '.join(w for w in s.split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv'))


def parse_b365(folder):
    games = {}
    for f, (stat, bot, mname, word) in MK.items():
        p = os.path.join(folder, f + '.txt')
        if not os.path.exists(p): continue
        txt = open(p).read().strip()
        for g in filter(None, txt.split('#')):
            title, when, rows = g.split('~', 2)
            gm = games.setdefault(title, {'title': title, 'when': when, 'lines': []})
            for r in filter(None, rows.split(';')):
                nm, l5, ls = r.split('|')
                for kv in filter(None, ls.split(',')):
                    k, o = kv.split(':')
                    gm['lines'].append({'file': f, 'stat': stat, 'bot': bot, 'mkt': mname, 'word': word, 'name': nm, 'l5': l5, 'k': int(k), 'odds': float(o)})
    return list(games.values())


def kickoff(when, year):
    # "Ons 23 dec 01:10" (dansk tid)
    m = re.search(r'(\d{1,2})\s+([a-zæøå]{3})\w*\s+(\d{1,2}):(\d{2})', when.lower())
    d, mon, hh, mm = int(m.group(1)), DA_MON[m.group(2)], int(m.group(3)), int(m.group(4))
    t = pd.Timestamp(year=year, month=mon, day=d, hour=hh, minute=mm, tz='Europe/Copenhagen')
    now = pd.Timestamp.now(tz='Europe/Copenhagen')
    if (t - now).days < -180: t = t.replace(year=year + 1)  # januar-kampe læst i december (fx nytårsnat)
    elif (t - now).days > 180: t = t.replace(year=year - 1)
    night = hh < 12
    us_date = (t - pd.Timedelta(days=1)).date() if night else t.date()
    return t, night, us_date


def role_txt(s5, p0, p1):
    """Forklaring til rolle-kalibreringen (24/12)."""
    n = int(round(5 * (0 if s5 != s5 else s5)))
    if n == 0: hvem = 'Han er kommet ind fra bænken i sine sidste 5 kampe, og bænkspillere'
    elif n == 5: hvem = 'Han er startet i alle sine sidste 5 kampe, og faste startere'
    else: hvem = f'Han er startet i {n} af sine sidste 5 kampe, og spillere med skiftende rolle'
    return f"{hvem} rammer i vores test lidt {'oftere' if p1 > p0 else 'sjældnere'} end den rå model, så modellens chance er sat {'op' if p1 > p0 else 'ned'} fra {100 * p0:.0f} % til {100 * p1:.0f} %. "


def main(argv):
    global LINES
    src, b365 = argv[0], argv[1]
    LINES = '--lines' in argv
    inj = argv[argv.index('--injuries') + 1] if '--injuries' in argv else None
    out = argv[argv.index('--write') + 1] if '--write' in argv else None
    year = int(argv[argv.index('--year') + 1]) if '--year' in argv else dt.date.today().year
    prm = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'params.json')))
    out_names, out_only, inj_team, quest_names = set(), set(), {}, set()
    doubt_raw = []
    if inj and os.path.exists(inj):
        for line in open(inj):
            if '|' in line:
                nm, st, *tm_ = line.strip().split('|')
                if tm_ and st.lower() in ('out', 'ude'): inj_team.setdefault(tm_[0], []).append(nm)
                if st.lower() in ('out', 'doubtful', 'questionable', 'ude', 'tvivlsom'): out_names.add(norm(nm))
                if st.lower() in ('out', 'ude'): out_only.add(norm(nm))
                if st.lower() == 'questionable': quest_names.add(norm(nm))
                if tm_ and st.lower() in ('doubtful', 'questionable', 'tvivlsom'): doubt_raw.append((nm, tm_[0]))
    d = F.load(src, [2025, 2026, 2027])
    cur = d[d.season == d.season.max()]
    last = cur.sort_values('ts').groupby('athlete_id').tail(1)
    teams = cur.groupby('team_name')['team_id'].first().to_dict()
    # Frederik 25/12 15:46: et spil, der afhænger af om en tvivlsom spiller spiller, er ikke sikkert og må ikke på de sikre kuponer.
    # Vigtig tvivlsom spiller = mindst DOUBT_MIN minutter i snit i år eller i de sidste 5 kampe.
    pl_ = cur[cur.played].sort_values('ts')
    key_doubt = {}
    for nm, tn in doubt_raw:
        r_ = pl_[pl_.athlete_display_name.map(norm) == norm(nm)]
        if len(r_) and max(r_.minutes.mean(), r_.minutes.tail(5).mean()) >= DOUBT_MIN: key_doubt.setdefault(tn, []).append(nm)
    if key_doubt: print('  vigtige tvivlsomme:', key_doubt)
    tname = {v: k for k, v in teams.items()}
    games = parse_b365(b365)
    glp = game_lines(argv[argv.index('--games') + 1], year, inj_team) if '--games' in argv else []
    for flag, kind in (('--alt-hc', 'hc'), ('--alt-tot', 'tot')):
        if flag in argv: glp += alt_lines(argv[argv.index(flag) + 1], kind, year, inj_team)
    spreads = {}
    if '--games' in argv:
        for g_ in filter(None, open(argv[argv.index('--games') + 1]).read().strip().split('#')):
            f_ = g_.split('|'); spreads[f"{' '.join(f_[2].split()[1:])} @ {' '.join(f_[3].split()[1:])}"] = float(f_[4].split(':')[0])
    fut, meta = [], {}
    for gi, g in enumerate(games):
        away_t, home_t = [' '.join(x.strip().split()[1:]) for x in g['title'].split('@')]
        t, night, usd = kickoff(g['when'], year)
        ha = {teams[away_t]: 'away', teams[home_t]: 'home'}
        opp = {teams[away_t]: teams[home_t], teams[home_t]: teams[away_t]}
        cand = last[last.team_id.isin(ha)]
        gid = f'F{gi}'
        meta[gid] = dict(match=f'{away_t} @ {home_t}', time=t.strftime('%H:%M'), night=bool(night), ts=int(t.timestamp() * 1000), date=str(usd),
                         home=home_t, away=away_t)
        for nm in sorted({l['name'] for l in g['lines']}):
            n = norm(nm)
            hit = cand[cand.athlete_display_name.map(norm) == n]
            if hit.empty:  # efternavn + første bogstav
                ln = n.split()[-1]; fi = n[0]
                hit = cand[cand.athlete_display_name.map(lambda s: norm(s).split()[-1] == ln and norm(s)[0] == fi)]
            if len(hit) != 1:
                print('  ingen sikker match for', nm, 'i', g['title']); continue
            r = hit.iloc[0].copy()
            r['game_id'] = gid; r['ts'] = t.tz_convert('UTC'); r['gdate'] = pd.Timestamp(usd); r['game_date'] = usd
            r['opponent_team_id'] = opp[r.team_id]; r['home'] = int(ha[r.team_id] == 'home')
            for s in F.STATS: r[s] = np.nan
            r['minutes'] = np.nan; r['b365name'] = nm
            fut.append(r)
    if not fut: print('ingen spillere'); return glp
    F_ = pd.DataFrame(fut)
    allr = pd.concat([d.assign(b365name=None), F_], ignore_index=True)
    allr['played'] = allr['played'].astype(bool) | allr['b365name'].notna()
    feat = F.player_features(allr)
    feat = feat[feat.b365name.notna()].copy()
    feat['pg'] = feat['athlete_position_abbreviation'].map(M.pos_group)
    for c, parts in M.COMBOS.items(): pass
    mus = {s: M.mu(feat, s, prm['minutes'], prm['stats'], prm['league']).values for s in M.BASE + list(M.COMBOS)}
    mins = M.minutes_hat(feat, prm['minutes']).values
    # rolle-tjek (23/12): minutter i kampe med nattens faste holdkammerater (ikke meldt ude/tvivlsom)
    absent = out_names - quest_names
    ctxs = C.live_ctx(cur, feat[['athlete_id', 'team_id']], absent, norm)
    m_ctx = C.adjust_minutes(mins, np.array([c['n_ctx'] for c in ctxs], float), np.array([c['ctx_mean'] for c in ctxs], float),
                             np.array([c['ctx_ewm'] for c in ctxs], float), prm['minutes']['a'], C.K_CTX)
    cfac = m_ctx / np.maximum(mins, 1e-6)
    mins = mins * cfac
    rfs = {b: np.array([C.rate_factor(c['sums'], b, C.K_R) for c in ctxs]) for b in M.BASE}
    for b in M.BASE: mus[b] = mus[b] * cfac * rfs[b]
    for c_, parts in M.COMBOS.items(): mus[c_] = sum(mus[b] for b in parts)
    mus0 = {s_: M.mu(feat, s_, prm['minutes'], prm['stats'], prm['league']).values for s_ in mus}
    lastg = [C.last_game(cur, r.athlete_id, r.team_id) for r in feat.itertuples()]
    # nye fravær: spillere der er meldt ude i aften, men spillede mindst 15 min i holdets seneste kamp
    lastgame = cur.sort_values('ts').groupby('team_id')['game_id'].last()
    lg = cur[cur.game_id.isin(lastgame.values) & cur.played]
    missmin = {}
    for r in lg.itertuples():
        if lastgame.get(r.team_id) == r.game_id and norm(r.athlete_display_name) in out_only and r.minutes >= 15:
            missmin[r.team_id] = missmin.get(r.team_id, 0) + r.minutes
    # første kamp efter fravær: hvor mange af holdets kampe har spilleren misset lige før i aften?
    tg = cur[['team_id', 'game_id', 'ts']].drop_duplicates(['team_id', 'game_id']).sort_values('ts')
    tg['tgn'] = tg.groupby('team_id').cumcount()
    tgl = tg.groupby('team_id')['tgn'].max().to_dict()
    pl = cur[cur.played].merge(tg[['team_id', 'game_id', 'tgn']], on=['team_id', 'game_id']).sort_values('ts')
    plast = pl.groupby('athlete_id').tail(1).set_index('athlete_id')
    gaps = np.array([int(tgl[r.team_id] - plast.loc[r.athlete_id, 'tgn']) if r.athlete_id in plast.index and plast.loc[r.athlete_id, 'team_id'] == r.team_id else 0
                     for r in feat.itertuples()])
    retf = np.array([next((f_ for lo, hi, f_ in RET if lo <= g <= hi), 1.0) for g in gaps])
    mins = mins * retf
    for s_ in mus: mus[s_] = mus[s_] * retf
    feat['mh'] = mins
    avail = feat[~feat.b365name.map(norm).isin(out_names)]
    tot = avail.groupby(['game_id', 'team_id'])['mh'].sum().to_dict()
    boost = np.array([1 + F_ABSENT * missmin.get(r.team_id, 0) * (r.mh / max(tot.get((r.game_id, r.team_id), 1), 1)) / max(r.mh, 1)
                      for r in feat.itertuples()])
    mins = mins * boost
    for s_ in mus: mus[s_] = mus[s_] * boost
    dk1 = lambda x: f'{x:.1f}'.replace('.', ',')
    # små risikofaktorer (25/12): svingende minutter, ny i holdet, lang pause, meget store minuttal
    pl2 = cur[cur.played].sort_values('ts')
    risk = []
    for r in feat.itertuples():
        h_ = pl2[pl2.athlete_id == r.athlete_id]
        msd = float(h_.minutes.tail(10).std()) if len(h_) >= 5 else 0.0
        gpt = int((h_.team_id == r.team_id).sum())
        mpg_ = float(h_.minutes.mean()) if len(h_) else 0.0
        why_, z = [], 0.0
        if msd > 7: z += RISK['msd']; why_.append(f'hans minutter svinger meget fra kamp til kamp (spredning {msd:.0f} min)')
        if gpt <= 4: z += RISK['team0_4']; why_.append(f'han har kun spillet {gpt} kampe for holdet')
        elif gpt <= 9: z += RISK['team5_9']; why_.append(f'han har kun spillet {gpt} kampe for holdet')
        if r.rest == r.rest and r.rest >= 4: z += RISK['rest4']; why_.append(f'holdet har haft {int(r.rest) - 1} dages pause')
        if mpg_ >= 36: z += RISK['mpg36']; why_.append(f'han spiller {mpg_:.0f} minutter i snit, og så store minuttal holder sjældent')
        risk.append((z, why_))
    idx = {(r.game_id, r.b365name): i for i, r in enumerate(feat.itertuples())}
    picks = []
    for gi, g in enumerate(games):
        gid = f'F{gi}'; mt = meta[gid]
        for l in g['lines']:
            i = idx.get((gid, l['name']))
            if i is None: continue
            f = feat.iloc[i]
            if norm(l['name']) in out_names: continue
            m = mus[l['stat']][i]
            pm = float(M.p_atleast(l['stat'], l['k'], np.array([m]), prm['dist'][l['stat']])[0])
            sp_ = spreads.get(mt['match'])
            pm_nob = pm
            if sp_ is not None and 'blow' in prm:
                pm = blow_p(l['stat'], l['k'], {b: mus[b][i] for b in M.BASE}, mins[i], sp_, prm)
            # rolle-kalibrering (24/12): bænkspillere rammer lidt sjældnere og faste startere lidt oftere end den rå model (backtest 2026-27)
            pm_raw = pm
            if 'cal' in prm: pm = float(M.calibrate([pm], [f.start_l5], prm['cal'])[0])
            pm_cal = pm
            if risk[i][0]:
                pm = float(1 / (1 + np.exp(-(np.log(pm / (1 - pm)) + risk[i][0]))))
            pmk = 1 / (l['odds'] * MARGIN)
            prob = W_MODEL * pm + (1 - W_MODEL) * pmk if pm <= pmk else W_MODEL_HI * pm + (1 - W_MODEL_HI) * pmk
            mk, lk = keep(prob, l['odds'])
            if not (mk or lk): continue
            st = l['stat']; base = M.COMBOS.get(st, [st])
            gp = int(f.gp); avg = sum(f[f'{b}_cum'] for b in base) / max(gp, 1); mpg = f.min_cum / max(gp, 1)
            l10 = sum(f[f'{b}_l10'] for b in base) / max(f.gp_l10, 1) if f.gp_l10 == f.gp_l10 else avg
            oppn = mt['home'] if f.home == 0 else mt['away']
            oa = [f[f'alc_{b}'] / f[f'cum_{b}'] for b in base if f[f'cum_{b}'] == f[f'cum_{b}']]
            opp_txt = f'{oppn} giver {"" if not oa else ("%+d %%" % round(100 * (np.mean(oa) - 1)))} i forhold til ligasnittet' if oa else ''
            word = l['word']
            gap = gaps[i]
            lowtxt, unexplained = C.low_reason(lastg[i], ctxs[i], base, l['k'], word, dk1) if not gap else ('', False)
            why = (f"{l['name']} har snittet {dk1(avg)} {word} på {mpg:.0f} minutter i {gp} kampe i år og {dk1(l10)} i de sidste {int(f.gp_l10 or 0)}. "
                   f"Sidste 5 hos bet365 (nyeste sidst): {l['l5'].replace('.', ', ')}. "
                   + (f"Han har ikke spillet i holdets sidste {gap} kamp{'e' if gap > 1 else ''}, og i første kamp tilbage scorer spillere i vores test ca. {round(100 * (1 - retf[i]))} % mindre end normalt, så det er trukket fra. " if gap else '')
                   + (f"I de {ctxs[i]['n_ctx']} kampe, hvor nattens faste holdkammerater ({', '.join(ctxs[i]['key'])}) alle spillede, fik han {ctxs[i]['ctx_mean']:.0f} minutter i snit mod {mpg:.0f} i alle kampe"
                      + (f" og lavede {'færre' if mus[st][i] / max(mus0[st][i] * cfac[i], 1e-6) < 1 else 'flere'} {word} pr. minut" if abs(mus[st][i] / max(mus0[st][i] * cfac[i], 1e-6) - 1) >= 0.04 else '')
                      + f", så vores forventning er sat {'ned' if mus[st][i] < mus0[st][i] else 'op'}. " if (abs(cfac[i] - 1) >= 0.04 or abs(mus[st][i] / max(mus0[st][i], 1e-6) - 1) >= 0.05) and ctxs[i]['n_ctx'] else '')
                   + lowtxt
                   + f"Vi forventer ca. {mins[i]:.0f} minutter og {dk1(m)} {word} i nat. "
                   + (f"{opp_txt}. " if opp_txt else '') + ("Holdet spiller to dage i træk. " if f.rest == 1 else '')
                   + (f"Holdet mangler i nat spillere, der stod for {missmin[f.team_id]:.0f} minutter i sidste kamp, så der er mere spilletid at hente. " if missmin.get(f.team_id) else '')
                   + (blow_txt(sp_, mins[i], pm_nob, pm_raw, dk1) if sp_ is not None and abs(pm_raw - pm_nob) >= 0.01 else '')
                   + (role_txt(f.start_l5, pm_raw, pm) if (pm_raw - pm >= 0.01 or pm - pm_raw >= 0.02) else '')
                   + (f"Vores test af 3 sæsoner viser, at spil rammer lidt sjældnere, når {' og '.join(risk[i][1])}, så chancen er sat ned fra {100 * pm_cal:.0f} % til {100 * pm:.0f} %. " if pm_cal - pm >= 0.005 else '')
                   + (f"Han ventes kun at spille ca. {mins[i]:.0f} minutter, og bænkspillere under {LOWMIN} minutter har ramt for sjældent hos os, så spillet kommer ikke på de sikre kuponer. " if mins[i] < LOWMIN else '')
                   + f"Modellen giver {100 * pm:.0f} % for {l['k']}+, bet365's pris svarer til {100 * pmk:.0f} %."
                   + (" Modellen er mere optimistisk end bet365, og dér har bet365 ramt bedst hos os, så chancen vægter bet365 tungest." if pm > pmk + 0.005 else ''))
            pid = re.sub(r'[^a-z0-9]+', '-', f"{mt['date']}-nba-{mt['away']}-{mt['home']}-{l['file']}-{l['name']}-{l['k']}".lower())
            picks.append(dict(id=pid, date=mt['date'], league='NBA', match=mt['match'], time=mt['time'], night=mt['night'], ts=mt['ts'],
                              bot=l['bot'], mkt=l['mkt'], sel=f"{l['name']} {l['k']}+ {word}", odds=l['odds'], prob=round(100 * prob, 1),
                              model=round(100 * pm, 1), conf='Mellem', status='open', pick=False, value=False, why=why, nopick=unexplained or mins[i] < LOWMIN, _main=mk,
                              **({'lowmin': True} if mins[i] < LOWMIN else {}),
                              _team=tname.get(f.team_id, '')))
    for p in picks: set_doubt(p, key_doubt.get(p.pop('_team'), []))  # tvivlsomme spillere får selv ingen spil (out_names)
    for p in glp: set_doubt(p, [n for tn in p['match'].split(' @ ') for n in key_doubt.get(tn, [])])
    # pick (Chef-Bent for NBA): det sikreste spil pr. kamp med odds 1,20-1,60, mindst 70 % og fair pris
    for m in {p['match'] for p in picks}:
        c = [p for p in picks if p['match'] == m and 1.2 <= p['odds'] <= 1.6 and p['prob'] >= 70 and p['prob'] / 100 * p['odds'] >= 0.99 and not p['nopick'] and p['_main'] and not p.get('doubt')]
        if c: max(c, key=lambda p: p['prob'])['pick'] = True
    for p in picks: p.pop('nopick', None)
    if missmin: print('  nye fravær (min):', {k: round(v) for k, v in missmin.items()})
    days = {m['date'] for m in meta.values()}
    return picks + [p for p in glp if p['date'] in days]  # kamplinjer kun for de dage, hvor spillerspillene også er læst


if __name__ == '__main__':
    ALL = main(sys.argv[1:])
    P = [dict(p) for p in ALL if p.get('_main')]
    for p in P: p.pop('_main', None)
    print(len(P), 'spil')
    for p in sorted(P, key=lambda x: -x['prob'])[:25]:
        print(f"{p['prob']:5.1f} (model {p['model']:5.1f}) {p['odds']:.2f} edge {100*(p['prob']/100*p['odds']-1):+5.1f}% | {p['match']} | {p['sel']}{'  <- PICK' if p['pick'] else ''}")
    if '--write' in sys.argv:
        fpath = sys.argv[sys.argv.index('--write') + 1]
        old = json.load(open(fpath))
        now = int(dt.datetime.now().timestamp() * 1000)
        prev = {x['id']: x for x in old}
        for p in P: p.update(book='bet365', n=1, stake=1, createdAt=prev.get(p['id'], {}).get('createdAt', now))
        # åbne NBA-spil i de kampe, der er læst igen, erstattes helt (så gamle linjer, som bet365 har fjernet, ikke bliver hængende)
        redo = {(p['date'], p['match']) for p in P}
        new = [x for x in old if not (x.get('league') == 'NBA' and (x['date'], x['match']) in redo and x.get('status') == 'open')] + P
        json.dump(new, open(fpath, 'w'), ensure_ascii=False, indent=0)
        print('skrev', len(P), 'NBA-spil til', fpath)
    if '--lines' in sys.argv:
        # alle læste linjer (også under 60 % og op til odds 3,50) til Lucky Lotte; én fil pr. NBA-dato, afregnes af settle.py
        lpath = sys.argv[sys.argv.index('--lines') + 1]
        L = [dict(p) for p in ALL]
        for p in L: p.pop('_main', None); p.update(book='bet365', pick=False, value=False)
        old = json.load(open(lpath)) if os.path.exists(lpath) else []
        redo = {(p['date'], p['match']) for p in L}
        new = [x for x in old if not ((x['date'], x['match']) in redo and x.get('status') == 'open')] + L
        os.makedirs(os.path.dirname(lpath) or '.', exist_ok=True)
        json.dump(new, open(lpath, 'w'), ensure_ascii=False, indent=0)
        print('skrev', len(L), 'linjer til', lpath)
