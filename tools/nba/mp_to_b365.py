"""Lægger tabellerne fra bet365's NBA-kampsider (nbaMP i bet365_nba.js) ind i b365/<marked>.txt, som build_picks.py læser.

Brug: python3 -I tools/nba/mp_to_b365.py <mp-mappe> <b365-mappe> <gamelines.txt>
  <mp-mappe>/<nøgle>.txt: én fil pr. kamp. Nøglen er udeholdets forkortelse med små bogstaver (tor = TOR Raptors @ WAS Wizards).
  Indholdet er det, nbaMP gemmer: "Sektion~navn|l5|k:odds,...;...#Sektion~...".
Kampens titel og tid hentes fra gamelines.txt (nbaGames). En spiller fra kampsiden erstatter samme spiller i den fil, der
ligger i forvejen (kampsiden er nyest). Andre spillere, fx fra NBA-sidens Point-fane, bliver stående.
"""
import os, sys

SEC = {'point': 'point', 'points': 'point', '3-point scoret': 'threes', 'threes made': 'threes', 'rebounds': 'rebounds',
       'assists': 'assists', 'point, assists & rebounds': 'pra', 'points, assists & rebounds': 'pra', 'steals': 'steals',
       'blocks': 'blocks', 'point & assists': 'pa', 'points & assists': 'pa', 'point & rebounds': 'pr', 'points & rebounds': 'pr',
       'assists & rebounds': 'ra', 'rebounds & assists': 'ra'}


def read(fp):
    out = {}  # titel -> [tid, {navn: række}]
    if os.path.exists(fp):
        for g in open(fp, encoding='utf-8').read().strip().split('#'):
            if g.count('~') >= 2:
                title, time, rows = g.split('~', 2)
                out[title] = [time, {r.split('|')[0]: r for r in rows.split(';') if r}]
    return out


def main(mpd, bd, glf):
    games = {}
    for g in open(glf, encoding='utf-8').read().strip().split('#'):
        f = g.split('|')
        if len(f) >= 4:
            games.setdefault(f[2].split()[0].lower(), (f'{f[2]} @ {f[3]}', f'{f[0]} {f[1]}'))  # første (tidligste) kamp vinder
    upd = {}
    for fn in sorted(os.listdir(mpd)):
        key = fn.rsplit('.', 1)[0].split('_')[0].lower()
        if key not in games:
            print('ukendt kamp:', fn); continue
        title, time = games[key]
        for sec in open(os.path.join(mpd, fn), encoding='utf-8').read().strip().split('#'):
            if '~' not in sec: continue
            name, rows = sec.split('~', 1)
            mk = SEC.get(name.strip().lower())
            if not mk:
                print('  ukendt sektion, springes over:', repr(name), 'i', fn); continue
            d = upd.setdefault(mk, {}).setdefault(title, [time, {}])
            for r in rows.split(';'):
                if r: d[1][r.split('|')[0]] = r
    for mk, gs in sorted(upd.items()):
        fp = os.path.join(bd, mk + '.txt')
        cur = read(fp)
        for title, (time, rows) in gs.items():
            cur.setdefault(title, [time, {}])[1].update(rows)
        open(fp, 'w', encoding='utf-8').write('#'.join(f'{t}~{tm}~' + ';'.join(r.values()) for t, (tm, r) in cur.items()))
        print(f'{mk}: ' + ', '.join(f'{t.split(" @ ")[0]} {len(r)} spillere' for t, (tm, r) in cur.items()))


if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:4])
