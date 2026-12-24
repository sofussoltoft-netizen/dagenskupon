import sys
exec(open('/tmp/kk/s/bt.py').read().split("if __name__ == '__main__':")[0])
import pickle
F = pd.read_pickle('/tmp/kk/F2.pkl')
M = pickle.load(open('/tmp/kk/models.pkl','rb'))
o, ct, cm = M['v3 ewma']
pr = lambda d, x: x[3].predict((d[x[0]].values - x[1]) / x[2])
# model trained on 2122-2526 (fit2) -- the pickled one is fit on tr2
F = F.sort_values('dt', kind='stable').reset_index(drop=True)
F['lh'] = pr(F, o[0]); F['la'] = pr(F, o[1])
def dyn(F, N, prior, scope):
    cal = np.ones(len(F)); buf = {}
    for i, r in enumerate(F.itertuples()):
        key = 'all' if scope == 'all' else r.lg
        b = buf.setdefault(key, [])
        a = sum(x[0] for x in b[-N:]); p = sum(x[1] for x in b[-N:])
        cal[i] = (a + prior * 4.3) / (p + prior * 4.3)
        b.append((r.hk + r.ak, r.lh + r.la))
    return cal
res = []
te = (F.season == '2627') & (F.n_h >= 5) & (F.n_a >= 5); va = (F.season == '2526') & (F.n_h >= 5) & (F.n_a >= 5)
late = te & (F.dt >= '2026-11-01')
for nm, msk in (('2526', va), ('2627', te), ('2627 nov-dec', late)):
    d = F[msk]; res.append(score(d.lh.values, d.la.values, d, ct, cm, f'{nm} v3 ewma (fast)'))
for N, prior, scope in ((100, 20, 'all'), (200, 30, 'all'), (400, 50, 'all'), (60, 15, 'lg'), (120, 30, 'lg')):
    F['c'] = dyn(F, N, prior, scope)
    for nm, msk in (('2526', va), ('2627', te), ('2627 nov-dec', late)):
        d = F[msk]; res.append(score(d.lh.values * d.c.values, d.la.values * d.c.values, d, ct, cm, f'{nm} dyn N{N} {scope}'))
print(pd.DataFrame(res).to_string(index=False))
