(async()=>{
const {db}=window.__KK;
const all=await new Promise(r=>{const q=db.transaction('m').objectStore('m').getAll();q.onsuccess=()=>r(q.result);});
const D=[].concat(...all).sort((a,b)=>a[2]-b[2]);
const UT=0,EV=1,TS=2,TM=3,OP=4,HM=5,PL=6,POS=7,ST=8,MIN=9,SOT=10,SH=11,FO=12,WF=13,TK=14,OFF=15,Y=16,R=17;
const cur=new Set([96668,97268,95836,97464,96127].map(x=>x%100000));
const tm={};for(const r of D){const k=r[EV]+'_'+r[TM];tm[k]=tm[k]||{ev:r[EV],ts:r[TS],us:r[UT],tm:r[TM],op:r[OP],sot:0};tm[k].sot+=r[SOT];}
const TMs=Object.values(tm).sort((a,b)=>a.ts-b.ts);const hist={},lg={},P={};
for(const t of TMs){const o=tm[t.ev+'_'+t.op];if(!o)continue;const h=hist[t.us+'_'+t.tm]=hist[t.us+'_'+t.tm]||[];const L=lg[t.us]=lg[t.us]||{n:0,s:0};
 P[t.ev+'_'+t.tm]={n:h.length,conc:h.length?h.reduce((s,x)=>s+x,0)/h.length:null,lgs:L.n?L.s/L.n:null};h.push(o.sot);L.n++;L.s+=t.sot;}
const tot={};for(const r of D){if(!r[MIN])continue;const k=r[PL]+'|'+r[UT];const o=tot[k]=tot[k]||{pl:r[PL],us:r[UT],ts:r[TS],min:0,s:0,t:0};o.min+=r[MIN];o.s+=r[SOT];o.t+=r[TK];if(r[TS]<o.ts)o.ts=r[TS];}
const byP={};for(const o of Object.values(tot))(byP[o.pl]=byP[o.pl]||[]).push(o);
const prior={};for(const pl in byP){const L=byP[pl];for(const x of L){const b=L.filter(z=>z.ts<x.ts-86400*60);const m=b.reduce((a,z)=>a+z.min,0);
 prior[pl+'|'+x.us]=m>=450?{s90:b.reduce((a,z)=>a+z.s,0)/m*90,t90:b.reduce((a,z)=>a+z.t,0)/m*90,min:m}:null;}}
const ph={},rows=[];
for(const r of D){const key=r[UT]+'_'+r[PL];const h=ph[key]=ph[key]||[];const app=h.filter(x=>x.min>0);
 if(r[ST]===1&&r[MIN]>0&&app.length>=5&&r[POS]!=='G'&&r[POS]){const st5=app.filter(x=>x.st).slice(-5);const pt=P[r[EV]+'_'+r[OP]];
  rows.push({test:cur.has(r[UT]%100000),pos:r[POS],sot:r[SOT],tk:r[TK],y:(r[Y]+r[R])>0?1:0,apps:app.length,tmin:app.reduce((a,x)=>a+x.min,0),
   s:app.reduce((a,x)=>a+x.sot,0),t:app.reduce((a,x)=>a+x.tk,0),yel:app.reduce((a,x)=>a+x.y,0),fo:app.reduce((a,x)=>a+x.fo,0),
   em:st5.length?st5.reduce((a,x)=>a+x.min,0)/st5.length:70,home:r[HM],opp:(pt&&pt.n>=3&&pt.lgs)?pt.conc/pt.lgs:1,pr:prior[r[PL]+'|'+r[UT]]});}
 h.push({min:r[MIN],sot:r[SOT],st:r[ST],y:r[Y]+r[R],fo:r[FO],tk:r[TK]});}
const fact=n=>{let f=1;for(let i=2;i<=n;i++)f*=i;return f};
const lgam=x=>{const g=[76.18009172947146,-86.50532032941677,24.01409824083091,-1.231739572450155,0.1208650973866179e-2,-0.5395239384953e-5];let y=x,t=x+5.5;t-=(x+0.5)*Math.log(t);let s=1.000000000190015;for(const gg of g)s+=gg/++y;return -t+Math.log(2.5066282746310005*s/x)};
const ge=(mu,k,v)=>{let c=0;if(v<=1.001){for(let i=0;i<k;i++)c+=Math.exp(-mu)*Math.pow(mu,i)/fact(i);return 1-c}const r=mu/(v-1),p=r/(r+mu);for(let i=0;i<k;i++)c+=Math.exp(lgam(i+r)-lgam(r)-lgam(i+1)+r*Math.log(p)+i*Math.log(1-p));return 1-c};
const ll=(p,y)=>{p=Math.min(1-1e-4,Math.max(1e-4,p));return -(y*Math.log(p)+(1-y)*Math.log(1-p))};
const ev=(fn,sel,tgt)=>{const o={tr:[0,0],te:[0,0]};for(const x of rows){const p=fn(x);const y=sel(x);const b=x.test?o.te:o.tr;b[0]+=ll(p,y);b[1]++;}return [+(o.tr[0]/o.tr[1]).toFixed(4),+(o.te[0]/o.te[1]).toFixed(4)]};
const cal=(fn,sel)=>{const b={};for(const x of rows){if(!x.test)continue;const p=fn(x);const k=Math.min(9,Math.floor(p*10));b[k]=b[k]||[0,0,0];b[k][0]++;b[k][1]+=p;b[k][2]+=sel(x);}return Object.keys(b).map(k=>[+k,b[k][0],+(b[k][1]/b[k][0]).toFixed(2),+(b[k][2]/b[k][0]).toFixed(2)]).filter(z=>z[1]>=100)};
const PSM={D:0.154,M:0.445,F:0.95},TKP={D:1.81,M:1.85,F:0.98};
const sotM=(W,ha,oe,v,usePr,pw)=>(k)=>x=>{const rate=x.s/x.tmin*90;let base=PSM[x.pos]||0.45;let w=W;if(usePr&&x.pr){base=x.pr.s90;w=pw}const s=(rate*x.apps+base*w)/(x.apps+w);return ge(s*x.em/90*Math.pow(x.opp,oe)*(x.home?1+ha:1-ha),k,v)};
const out={n:rows.length,ntest:rows.filter(x=>x.test).length,sot:{},tk:{},y:{}};
const grid=[];for(const W of [8,15,25])for(const ha of [0.03,0.06])for(const oe of [0.5,1])for(const v of [1,1.15])for(const [u,pw] of [[0,0],[1,10],[1,20]])grid.push([W,ha,oe,v,u,pw]);
let best=null;for(const g of grid){const m=sotM(...g);const a=ev(m(1),x=>x.sot>=1?1:0),b=ev(m(2),x=>x.sot>=2?1:0);const sc=a[0]+b[0]*1.5;if(!best||sc<best.sc)best={g,sc,a,b};}
const v2=sotM(15,0.06,0.5,1,0,0);out.sot.v2=[ev(v2(1),x=>x.sot>=1?1:0),ev(v2(2),x=>x.sot>=2?1:0)];out.sot.best=best;
out.sot.calBest=cal(sotM(...best.g)(1),x=>x.sot>=1?1:0);out.sot.calV2=cal(v2(1),x=>x.sot>=1?1:0);
const tkM=(W,v,usePr,pw)=>(k)=>x=>{const rate=x.t/x.tmin*90;let base=TKP[x.pos]||1.6,w=W;if(usePr&&x.pr){base=x.pr.t90;w=pw}const s=(rate*x.apps+base*w)/(x.apps+w);return ge(s*x.em/90,k,v)};
let bt=null;for(const W of [5,10,20])for(const v of [1.2,1.4,1.6])for(const [u,pw] of [[0,0],[1,10],[1,20]]){const m=tkM(W,v,u,pw);const a=ev(m(1),x=>x.tk>=1?1:0),b=ev(m(2),x=>x.tk>=2?1:0);const sc=a[0]+b[0];if(!bt||sc<bt.sc)bt={g:[W,v,u,pw],sc,a,b};}
const tv2=tkM(10,1.4,0,0);out.tk.v2=[ev(tv2(1),x=>x.tk>=1?1:0),ev(tv2(2),x=>x.tk>=2?1:0)];out.tk.best=bt;
const yM=(a,b,mix,fc)=>x=>{const rate=(x.yel+0.45)/(x.apps+3);const fo90=x.fo/x.tmin*90;return 1-Math.exp(-(a+b*(mix*rate+(1-mix)*fo90*fc)))};
let by=null;for(const a of [0.04,0.07,0.1])for(const b of [0.6,0.75,0.9])for(const mix of [0.3,0.5,0.7])for(const fc of [0.1,0.13,0.16]){const r=ev(yM(a,b,mix,fc),x=>x.y);if(!by||r[0]<by.r[0])by={g:[a,b,mix,fc],r};}
out.y.v2=ev(yM(0.07,0.75,0.5,0.13),x=>x.y);out.y.best=by;out.y.calBest=cal(yM(...by.g),x=>x.y);
window.__OUT3=out;return JSON.stringify({n:out.n,nt:out.ntest,sot:{v2:out.sot.v2,best:best.g,a:best.a,b:best.b},tk:{v2:out.tk.v2,best:bt.g,a:bt.a,b:bt.b},y:{v2:out.y.v2,best:by}});
})()
