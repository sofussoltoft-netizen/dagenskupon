import pandas as pd, numpy as np, math
from scipy.stats import poisson
from scipy.optimize import brentq
rows=[]
for L in ['E0','SP1','I1','D1','F1']:
    d=pd.read_csv(f'/tmp/kk/raw/{L}_2627.csv',encoding='utf-8-sig'); d['lg']=L; rows.append(d)
D=pd.concat(rows); D['dt']=pd.to_datetime(D.Date,dayfirst=True)
D=D[(D.dt>='2026-11-01')&(D.dt<='2026-11-30')].dropna(subset=['B365H','B365D','B365A','B365>2.5','B365<2.5','FTHG','FTAG'])
legs=[]
for r in D.itertuples():
    S=1/r.B365H+1/r.B365D+1/r.B365A; pH,pD,pA=(1/r.B365H)/S,(1/r.B365D)/S,(1/r.B365A)/S
    so=1/getattr(r,'_55') if False else None
    o25,u25=r[D.columns.get_loc('B365>2.5')+1],r[D.columns.get_loc('B365<2.5')+1]
    po25=(1/o25)/(1/o25+1/u25)
    lam=brentq(lambda l:1-poisson.cdf(2,l)-po25,0.2,8)
    g=r.FTHG+r.FTAG; m=f'{r.HomeTeam} – {r.AwayTeam}'
    c=[('Over 1,5 mål',1-poisson.cdf(1,lam),g>=2),('Under 4,5 mål',poisson.cdf(4,lam),g<=4),('Under 3,5 mål',poisson.cdf(3,lam),g<=3),
       (f'{r.HomeTeam} eller uafgjort',pH+pD,r.FTHG>=r.FTAG),(f'{r.AwayTeam} eller uafgjort',pA+pD,r.FTAG>=r.FTHG),(f'{r.HomeTeam} eller {r.AwayTeam} vinder',pH+pA,r.FTHG!=r.FTAG)]
    for sel,p,y in c:
        odds=round(1/(p*1.05),2)
        if 1.15<=odds<=2.2 and p>=0.6: legs.append(dict(date=r.dt.date().isoformat(),match=m,sel=sel,prob=p,odds=odds,y=bool(y)))
Lg=pd.DataFrame(legs)
def strict(c):
    c=c.sort_values('prob',ascending=False)
    # pareto pr kamp
    keep=[]
    for m,g in c.groupby('match'):
        b=-1
        for r in g.sort_values(['odds','prob'],ascending=[False,False]).itertuples():
            if r.prob>b: keep.append(r); b=r.prob
    keep.sort(key=lambda r:-r.prob)
    for lo,hi in ((1.7,2.0),(1.6,2.1)):
        best=None;l=[]
        def rec(i,o,ch):
            nonlocal best
            if len(l)>=2 and lo-1e-9<=o<=hi+1e-9 and (best is None or ch>best[0]+1e-12): best=(ch,o,l[:])
            if len(l)>=4 or o>=lo-1e-9: return
            for j in range(i,len(keep)):
                r=keep[j]
                if any(x.match==r.match for x in l): continue
                l.append(r);rec(j+1,o*r.odds,ch*r.prob);l.pop()
        rec(0,1,1)
        if best: return best
    return None
out=[]
for day,g in Lg.groupby('date'):
    c=g[(g.prob>=0.78)&(g.odds>=1.15)&(g.odds<=1.40)]
    b=strict(c)
    # gammel: sikreste 1.20-1.60 (forskellige kampe) til >=1.8, max 3
    t=g[(g.odds>=1.2)&(g.odds<=1.6)].sort_values('prob',ascending=False).drop_duplicates('match')
    k=[];o=1
    for r in t.itertuples():
        if len(k)>=3 or o>=1.8: break
        k.append(r);o*=r.odds
    out.append(dict(date=day,kampe=g.match.nunique(),ny=(None if b is None else all(x.y for x in b[2])),ny_odds=(None if b is None else round(b[1],2)),ny_ch=(None if b is None else round(b[0],3)),ny_ben=(0 if b is None else len(b[2])),
                    gl=(all(x.y for x in k) if k else None),gl_odds=round(o,2),gl_ch=round(np.prod([x.prob for x in k]),3) if k else None,
                    ny_sel=' + '.join(f'{x.sel} @{x.odds}' for x in b[2]) if b else ''))
O=pd.DataFrame(out); print(O.drop(columns='ny_sel').to_string(index=False))
v=O[O.ny.notna()]
print('dage',len(O),'ny kupon',len(v),'vandt',int(v.ny.sum()),'forventet',round(v.ny_ch.sum(),1),'| gammel vandt',int(O.gl.sum()),'af',O.gl.notna().sum(),'forventet',round(O.gl_ch.sum(),1))
print('ben ramt: ny', )
hit=Lg[(Lg.prob>=0.78)&(Lg.odds<=1.40)];print('alle ben >=78 % odds<=1,40:',len(hit),'ramte',round(hit.y.mean(),3),'sagde',round(hit.prob.mean(),3))
O.to_csv('/tmp/kk/novtryg.csv',index=False)
for r in O.itertuples(): print(r.date, r.ny, r.ny_sel)
