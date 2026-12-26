"""Afregner dagens fodboldspil ud fra færdige kampe fra ESPN (tools/espn_fb_results.js).

Frederik 26/12 15:27: "en gang i timen må du gerne opdatere siden med hvilke odds er gået hjem".
Den timevise kørsel henter færdige kampe i en espn.com-fane og kører:
    python3 tools/settle_fb.py <res.json> <dato>            (viser hvad der ville blive afgjort)
    python3 tools/settle_fb.py <res.json> <dato> --write    (skriver picks.json, data/lines/<dato>.json og cards.json)
Afgør: resultat, mål, hjørnespark, kort, skud på mål (kamp, hold og spiller), offside og tacklinger for hold og kamp.
Lader stå åbne (til aftenkørslen): tacklinger pr. spiller (ESPN har dem ikke), kortspil i kampe med rødt kort
(bet365 tæller røde kort på sin egen måde), og spil, der ikke kan læses.
Spillerspil på en spiller, der ikke kom på banen, bliver void (som hos bet365).
"""
import json, re, sys, time, unicodedata

R = __file__.rsplit('/tools/', 1)[0] + '/'
AL = {'tottenham hotspur': 'tottenham', 'afc bournemouth': 'bournemouth', 'brighton & hove albion': 'brighton',
      'ipswich town': 'ipswich', 'wolverhampton wanderers': 'wolverhampton', 'west ham united': 'west ham',
      'norwich city': 'norwich', 'stoke city': 'stoke', 'swansea city': 'swansea', 'queens park rangers': 'qpr',
      'preston north end': 'preston', 'derby county': 'derby', 'charlton athletic': 'charlton', 'cardiff city': 'cardiff',
      'blackburn rovers': 'blackburn', 'birmingham city': 'birmingham', 'west bromwich albion': 'west brom',
      'newcastle united': 'newcastle', 'manchester city': 'man city', 'manchester united': 'man utd', 'hull city': 'hull',
      'leeds united': 'leeds', 'nottingham forest': "nott'm forest", 'leicester city': 'leicester', 'luton town': 'luton',
      'sheffield united': 'sheff utd', 'sheffield wednesday': 'sheff wed', 'coventry city': 'coventry',
      'oxford united': 'oxford utd', 'wrexham afc': 'wrexham', 'bristol city': 'bristol city', 'millwall': 'millwall'}


def nz(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c)).replace('-', ' ').replace("'", '').strip()


def team(s):
    n = nz(s)
    return nz(AL.get(n, n))


def find_player(P, name):
    n = nz(name); tok = n.split()
    for p in P:
        if p['n'] and nz(p['n']) == n: return p
    for p in P:
        if not p['n']: continue
        s = nz(p['n']).split()
        if s[-1] == tok[-1] and (s[0][0] == tok[0][0] or len(s) == 1 or len(tok) == 1): return p
    return None


def judge(sel, H, A, T, P):
    """Returnerer ('won'|'lost'|'void'|None, tekst). None = kan ikke afgøres her."""
    h, a = T['home'], T['away']
    red = h.get('rc', 0) + a.get('rc', 0) > 0
    side = lambda t: h if t == H else a if t == A else None
    ou = lambda d, n, x: 'won' if (x > n if d.lower() == 'over' else x <= n) else 'lost'
    m = re.match(r'^(.+) vinder$', sel)
    if m and side(m.group(1)):
        s = side(m.group(1)); o = a if s is h else h
        return ('won' if s['g'] > o['g'] else 'lost'), None
    if sel == 'Uafgjort': return ('won' if h['g'] == a['g'] else 'lost'), None
    m = re.match(r'^(.+) eller uafgjort$', sel) or re.match(r'^Uafgjort eller (.+)$', sel)
    if m and side(m.group(1)):
        s = side(m.group(1)); o = a if s is h else h
        return ('won' if s['g'] >= o['g'] else 'lost'), None
    if sel in (H + ' eller ' + A, A + ' eller ' + H): return ('won' if h['g'] != a['g'] else 'lost'), None
    if sel.startswith('Begge hold scorer: '):
        y = h['g'] > 0 and a['g'] > 0; return ('won' if y == sel.endswith('ja') else 'lost'), None
    if sel.startswith('Begge hold får et kort: '):
        if red: return None, 'rødt kort'
        y = h['yc'] > 0 and a['yc'] > 0; return ('won' if y == sel.endswith('ja') else 'lost'), None
    KM = {'mål': 'g', 'hjørnespark i kampen': 'c', 'hjørnespark': 'c', 'kort': 'k', 'skud på mål i kampen': 'sot', 'skud på mål': 'sot',
          'offside i kampen': 'off', 'offside': 'off', 'tacklinger i kampen': 'tk', 'tacklinger': 'tk'}
    val = lambda s, k: s['yc'] + s['rc'] if k == 'k' else s[k]
    m = re.match(r'^(Over|Under) (\d+),5 (mål|hjørnespark i kampen|kort|skud på mål i kampen|offside i kampen|tacklinger i kampen)$', sel)
    if m:
        k = KM[m.group(3)]
        if k == 'k' and red: return None, 'rødt kort'
        return ou(m.group(1), int(m.group(2)), val(h, k) + val(a, k)), None
    m = re.match(r'^(.+) (over|under) (\d+),5 (mål|hjørnespark|kort|skud på mål|offside|tacklinger)$', sel)
    if m and side(m.group(1)):
        k = KM[m.group(4)]
        if k == 'k' and red: return None, 'rødt kort'
        return ou(m.group(2), int(m.group(3)), val(side(m.group(1)), k)), None
    m = re.match(r'^(.+?) (\d+)\+ skud på mål$', sel)
    if m:
        p = find_player(P, m.group(1))
        if not p: return ('void', 'ikke i truppen') if len(P) >= 30 else (None, 'spiller ikke fundet')
        if not p['app']: return 'void', 'spillede ikke'
        return ('won' if p['sot'] >= int(m.group(2)) else 'lost'), None
    return None, 'ukendt spil'


def main(path, date, write=False):
    RES = json.load(open(path))
    G = {}
    for r in RES.values():
        G[(team(r['T']['home']['team']), team(r['T']['away']['team']))] = r
    P = json.load(open(R + 'data/picks.json'))
    try: L = json.load(open(R + 'data/lines/%s.json' % date))
    except FileNotFoundError: L = []
    C = json.load(open(R + 'data/cards.json'))
    now = int(time.time() * 1000); n = {'won': 0, 'lost': 0, 'void': 0}; left = {}; done = set()
    for rows, is_line in ((P, False), (L, True)):
        for p in rows:
            if (not is_line and (p.get('date') != date or p.get('league') == 'NBA')) or p.get('status') in ('won', 'lost', 'void'): continue
            H, A = p['match'].split(' – ')
            g = G.get((team(H), team(A)))
            if not g: continue
            st, why = judge(p['sel'], H, A, g['T'], g['P'])
            if st is None:
                if not re.search(r'\d\+ tacklinger$', p['sel']): left[why] = left.get(why, 0) + 1
                continue
            p['status'] = st; p['settledAt'] = now
            p['actual'] = '%s %d-%d %s' % (H, g['T']['home']['g'], g['T']['away']['g'], A)
            if not is_line: n[st] += 1
            done.add(p['match'])
    for c in C:
        if c.get('date') != date or c.get('status') in ('won', 'lost', 'void'): continue
        H, A = c['match'].split(' – '); g = G.get((team(H), team(A)))
        if not g: continue
        p = find_player(g['P'], c['player'])
        if not p: left['kortspiller ikke fundet'] = left.get('kortspiller ikke fundet', 0) + 1; continue
        c['status'] = 'void' if not p['app'] else ('won' if p['yc'] + p['rc'] > 0 else 'lost'); c['settledAt'] = now
        print('KORT', c['player'], c['status'])
    print('kampe afgjort:', sorted(done)); print('poster:', n, 'ikke afgjort:', left)
    if write:
        json.dump(P, open(R + 'data/picks.json', 'w'), ensure_ascii=False, indent=0)
        if L: json.dump(L, open(R + 'data/lines/%s.json' % date, 'w'), ensure_ascii=False, indent=0)
        json.dump(C, open(R + 'data/cards.json', 'w'), ensure_ascii=False, indent=1)
        print('skrevet')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], '--write' in sys.argv)
