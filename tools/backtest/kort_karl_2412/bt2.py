import sys; sys.argv=['x']
exec(open('/tmp/kk/s/bt.py').read().split("if __name__ == '__main__':")[0])
for t in 'ha':
    for key in ('k','ko','f','fd'):
        F[f'{t}_{key}e'] = F[f'{t}_{key}e'].where(F[f'{t}_ne'] >= 5, F[f'{t}_{key}s']).fillna(F[f'{t}_{key}s'])
F['lg_r'] = F.lg_r.fillna(F.lga)
SETS = {
 'v3 sæson': (H_COLS, A_COLS),
 'v3 ewma': (['h_ke','h_k5','a_koe','lg_r','ref_dev','sup','close','h_fe','a_fde'], ['a_ke','a_k5','h_koe','lg_r','ref_dev','sup','close','a_fe','h_fde']),
 'v3 ewma+lga': (['h_ke','h_k5','a_koe','lg_r','lga','ref_dev','sup','close','h_fe','a_fde'], ['a_ke','a_k5','h_koe','lg_r','lga','ref_dev','sup','close','a_fe','h_fde']),
}
te = F[(F.season == '2627')&(F.n_h>=5)&(F.n_a>=5)]; va = F[(F.season == '2526')&(F.n_h>=5)&(F.n_a>=5)]
tr = F[F.season.isin(['2122','2223','2324','2425'])]; tr2 = F[F.season.isin(['2122','2223','2324','2425','2526'])]
res=[]; MODELS={}
for nm,(ch,ca) in SETS.items():
    o,ct,cm,pred = fit(tr,ch,ca); lh,la=pred(va); res.append(score(lh,la,va,ct,cm,'2526 '+nm))
    o,ct,cm,pred = fit(tr2,ch,ca); lh,la=pred(te); res.append(score(lh,la,te,ct,cm,'2627 '+nm))
    late=te[te.dt>='2026-11-01']; lh,la=pred(late); res.append(score(lh,la,late,ct,cm,'2627 nov-dec '+nm))
    MODELS[nm]=(o,ct,cm,pred)
lh,la=lam_v2(te,'frispark','lga',1.19); res.append(score(lh,la,te,1.181,1.01,'2627 v2 nu CAL1.19'))
late=te[te.dt>='2026-11-01']; lh,la=lam_v2(late,'frispark','lga',1.19); res.append(score(lh,la,late,1.181,1.01,'2627 nov-dec v2 nu CAL1.19'))
lh,la=lam_v2(late,'frispark','lga',1.0); res.append(score(lh,la,late,1.181,1.01,'2627 nov-dec v2 CAL1.0'))
print(pd.DataFrame(res).to_string(index=False))
import pickle; pickle.dump({k:(v[0],v[1],v[2]) for k,v in MODELS.items()}, open('/tmp/kk/models.pkl','wb'))
F.to_pickle('/tmp/kk/F2.pkl')
o=MODELS['v3 ewma'][0]
for x in o: print(dict(zip(x[0],np.round(x[3].coef_,3))),round(x[3].intercept_,3))
