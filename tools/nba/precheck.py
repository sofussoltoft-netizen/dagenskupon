"""NBA før-kamp-tjek (26/12). Kun bremser: en chance kan sættes ned, aldrig op.

Frederik 26/12 01:32 sagde ja til et tjek før NBA-kampene, fordi NBA-oddsene læses kl. 22 og kampene starter om natten.
Fremgangsmåde: læs bet365-fanerne, kamplinjerne, de alternative linjer og skaderne igen (samme trin som NBA-kørslen N3-N4),
kør build_picks ind i KOPIER af picks.json og linjefilen, og flet så kun bremserne ind i de rigtige filer med dette script.

Brug: python3 -I tools/nba/precheck.py --picks data/picks.json --lines data/lines/nba-<dato>.json \
        --fresh-picks /tmp/nbapre/picks.json --fresh-lines /tmp/nbapre/lines.json \
        --injuries /mnt/project-files/nba-data/injuries.txt --b365 /mnt/project-files/nba-data/b365 [--window 110] [--now <ms>] [--dry]

For hvert åbent NBA-spil, hvis kamp starter inden for --window minutter (og ikke er startet):
- closeOdds/closeAt = bet365's pris nu.
- prob = min(gammel chance, oddsbremsen (tools/brakes.py: odds steget mindst 5 %), den friske chance med nye odds og skader).
- doubt følger den friske beregning (en vigtig holdkammerat meldt tvivlsom giver doubt; er han meldt klar, fjernes det).
- Spillerspil, som build_picks ikke lavede igen: findes linjen stadig i de friske bet365-filer (--b365), bruges kun oddsbremsen
  (fx hvis oddsen er faldet under 1,15); er spilleren meldt ude: warn + doubt; er linjen helt væk: doubt.
- Kamplinjer, der mangler i de friske filer, røres ikke (en flyttet hovedlinje er ikke i sig selv et faresignal), og det gør
  spillerspil i markeder, hvis fane var lukket, heller ikke (rapporten viser dem under mkt_not_read).
- pick fjernes, hvis spillet ikke længere er sikkert nok (under 70 %, doubt). Der kommer aldrig nye pick til.
Kampe, der ikke var i de friske filer (fanen lukket), røres ikke og står i rapporten.
"""
import sys, os, json, time, argparse, re, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brakes


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z ]', '', s.replace('-', ' ')).split())


def dk(x, n=1):
    return f"{x:.{n}f}".replace('.', ',')


def player_of(p):
    m = re.match(r'(.+?) \d+\+ ', p.get('sel', ''))
    return m.group(1) if m else None


def load_inj(path):
    out = {}
    if path and os.path.exists(path):
        for ln in open(path):
            parts = ln.strip().split('|')
            if len(parts) >= 2 and parts[0]:
                out[norm(parts[0])] = parts[1].strip().lower()
    return out


def b365_index(folder):
    if not folder or not os.path.isdir(folder): return None
    import build_picks as B
    idx = {}
    for g in B.parse_b365(folder):
        for ln in g['lines']:
            idx[(ln['mkt'], norm(ln['name']), ln['k'])] = ln['odds']
    # markeder, hvis fane blev læst (en lukket fane siger intet om den enkelte spiller)
    idx['_read'] = {B.MK[f][2] for f in B.MK if os.path.exists(os.path.join(folder, f + '.txt')) and os.path.getsize(os.path.join(folder, f + '.txt')) > 0}
    return idx


def merge(rows, fresh, games, inj, now, window, rep, kind, bidx=None):
    changed = 0
    for p in rows:
        if p.get('league') != 'NBA' or p.get('status') != 'open': continue
        ts = p.get('ts') or 0
        if not (now < ts <= now + window * 60000): continue
        if p['match'] not in games:
            rep['not_read'].add(p['match']); continue
        f = fresh.get(p['id'])
        old = dict(prob=p['prob'], doubt=p.get('doubt'), pick=p.get('pick'), warn=p.get('warn'))
        if f:
            p['closeOdds'] = f['odds']; p['closeAt'] = now
            pd_, why_d = brakes.drift_brake(p['prob'], p['odds'], f['odds'])
            new = round(min(p['prob'], pd_, f['prob']), 1)
            if new < p['prob']:
                if why_d and pd_ <= f['prob']:
                    p['why'] = p.get('why', '') + ' ' + why_d
                else:
                    p['why'] = p.get('why', '') + (f" Før-kamp-tjekket (bet365 {dk(f['odds'], 2)} og nye skadesmeldinger) gav {dk(f['prob'])} %, "
                                                   f"så chancen er sat ned fra {dk(p['prob'])} %.")
                p['prob'] = new
            if f.get('doubt') and f['doubt'] != p.get('doubt'):
                p['doubt'] = f['doubt']
                p['why'] += f" Før kampstart: {f['doubt']} er meldt tvivlsom, så spillet holdes ude af de 3 sikreste, Tryg og Balance."
            elif p.get('doubt') and not f.get('doubt') and not str(p['doubt']).startswith('bet365'):
                p.pop('doubt', None)
                p['why'] += ' Før kampstart: den tvivlsomme spiller er meldt klar, så spillet er ikke længere usikkert.'
        else:
            pl = player_of(p)
            st = inj.get(norm(pl)) if pl else None
            km = re.search(r' (\d+)\+ ', p.get('sel', ''))
            bo = bidx.get((p.get('mkt'), norm(pl), int(km.group(1)))) if (bidx is not None and pl and km) else None
            if not pl:
                rep['gl_missing'] += 1
            elif bidx is not None and p.get('mkt') not in bidx['_read']:
                rep['mkt_not_read'].add(p.get('mkt'))
            elif bo and st != 'out':
                p['closeOdds'] = bo; p['closeAt'] = now
                pd_, why_d = brakes.drift_brake(p['prob'], p['odds'], bo)
                if pd_ < p['prob']:
                    p['prob'] = pd_; p['why'] = p.get('why', '') + ' ' + why_d
            elif st == 'out':
                p['warn'] = 'Meldt ude i dag'; p['doubt'] = f'{pl} er meldt ude'
                p['why'] = p.get('why', '') + f' Før kampstart: {pl} er meldt ude.'
            elif not str(p.get('doubt', '')).startswith('bet365'):
                p['doubt'] = 'bet365 havde ikke spillet åbent ved før-kamp-tjekket'
                p['why'] = p.get('why', '') + (' Ved før-kamp-tjekket havde bet365 ikke længere dette spil åbent (ofte på grund af nyt om spilleren '
                                               'eller en flyttet linje), så det holdes ude af de 3 sikreste, Tryg og Balance.')
        if p.get('pick') and (p['prob'] < 70 or p.get('doubt') or p.get('warn')):
            p['pick'] = False
        now_state = dict(prob=p['prob'], doubt=p.get('doubt'), pick=p.get('pick'), warn=p.get('warn'))
        if now_state != old:
            changed += 1
            if kind == 'picks':
                rep['changes'].append(f"{p['match']}: {p['sel']} {dk(old['prob'])} -> {dk(p['prob'])} %"
                                      + (f" (doubt: {p['doubt']})" if p.get('doubt') and p.get('doubt') != old['doubt'] else '')
                                      + (f" (odds {dk(p['odds'], 2)} -> {dk(p['closeOdds'], 2)})" if p.get('closeOdds') else ''))
        rep['checked_' + kind] += 1
    return changed


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--picks', required=True); ap.add_argument('--lines', required=True)
    ap.add_argument('--fresh-picks', required=True); ap.add_argument('--fresh-lines', required=True)
    ap.add_argument('--injuries'); ap.add_argument('--b365'); ap.add_argument('--window', type=int, default=110)
    ap.add_argument('--now', type=int, default=int(time.time() * 1000)); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(argv)
    P = json.load(open(a.picks)); L = json.load(open(a.lines)) if os.path.exists(a.lines) else []
    FP = json.load(open(a.fresh_picks)); FL = json.load(open(a.fresh_lines)) if os.path.exists(a.fresh_lines) else []
    # friske spil: kun dem build_picks netop har lavet (samme kampe som i de friske bet365-filer)
    fresh = {x['id']: x for x in FL if x.get('league') == 'NBA' and x.get('status') == 'open'}
    fresh.update({x['id']: x for x in FP if x.get('league') == 'NBA' and x.get('status') == 'open'})
    games = {x['match'] for x in fresh.values() if x.get('ts', 0) > a.now}
    inj = load_inj(a.injuries)
    bidx = b365_index(a.b365)
    rep = dict(changes=[], not_read=set(), mkt_not_read=set(), checked_picks=0, checked_lines=0, gl_missing=0)
    c1 = merge(P, fresh, games, inj, a.now, a.window, rep, 'picks', bidx)
    c2 = merge(L, fresh, games, inj, a.now, a.window, rep, 'lines', bidx)
    if not a.dry:
        if c1: json.dump(P, open(a.picks, 'w'), ensure_ascii=False, indent=0)
        if c2: json.dump(L, open(a.lines, 'w'), ensure_ascii=False, indent=0)
    rep['not_read'] = sorted(rep['not_read']); rep['mkt_not_read'] = sorted(rep['mkt_not_read'])
    rep['changed_picks'] = c1; rep['changed_lines'] = c2
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
