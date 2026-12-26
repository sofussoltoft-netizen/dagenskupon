/* Kupon Klubben – fælles datalag til designforslagene (22/12).
   Samme regler som forsiden: 3 sikreste, op til 6 bedste sikre spil, tryg + balance-kupon.
   Værdi-spil måles ikke længere og vises ikke. */
(function(){
const BOTS={hjorne:['Hjørne-Henning','🚩','#8fd3ff'],resultat:['Resultat-Rikke','🏆','#ffd60a'],mal:['Mål-Mads','⚽','#3ddc84'],skud:['Skarpe Søren','🎯','#ff9f1c'],kort:['Kort-Karl','🟨','#f4c430'],tackle:['Tackle-Tage','🦵','#e5383b'],offside:['Offside-Ole','🚫','#b28dff'],longshot:['Lucky Lotte','🚀','#ff6bcb'],chef:['Chef-Bent','🧠','#ffffff'],
  point:['Point-Peter','🏀','#ff8c42','nba'],rebound:['Rebound-Rasmus','🧲','#4cc9f0','nba'],assist:['Assist-Asger','🤝','#80ed99','nba'],trepoint:['Trepoint-Tobias','👌','#f72585','nba'],
  combo:['Combo-Carl','➕','#ffd166','nba'],forsvar:['Forsvars-Frede','🛡️','#9b5de5','nba'],handicap:['Handicap-Hans','⚖️','#00bbf9','nba'],total:['Total-Tine','🔢','#f15bb5','nba'],vinder:['Vinder-Vera','🥇','#fee440','nba']};
// Sport: ?s=nba / ?s=fodbold (huskes i browseren). Fodbold er standard.
const SPORT=(()=>{const q=new URLSearchParams(location.search).get('s');try{if(q=='nba'||q=='fodbold'){localStorage.kk_sport=q;return q}return localStorage.kk_sport=='nba'?'nba':'fodbold'}catch(e){return q=='nba'?'nba':'fodbold'}})();;
// Frederik 26/12 12:45: Championship kommer med sammen med top 5-ligaerne
const LEAGUES=['Premier League','La Liga','Serie A','Bundesliga','Ligue 1','Championship','Champions League','Europa League','Conference League'];
const LG=SPORT=='nba'?['NBA']:LEAGUES;
// NBA: date = kampdagen i USA (aftenen), time = dansk tid; ts = kampstart i ms. Kampe efter midnat får night:true.
const tkey=p=>p.ts||p.time||'';const byTime=(a,b)=>{const x=tkey(a),y=tkey(b);return x<y?-1:x>y?1:0};
const tm=p=>p.night?`${p.time} (nat)`:(p.time||'');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dk=(x,d=2)=>Number(x).toFixed(d).replace('.',',');
const edge=p=>p.prob/100*p.odds-1;
const ymd=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const pd=s=>{const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
const dayName=s=>pd(s).toLocaleDateString('da-DK',{weekday:'long',day:'numeric',month:'long'}).replace(/^./,c=>c.toUpperCase());
// Frederik 24/12 00:03: NBA-kampene (amerikansk dato) skal stå under "i dag" hele natten. NBA-dagen skifter derfor først kl. 12 dansk tid.
const dayNow=()=>ymd(new Date(Date.now()-(SPORT=='nba'?12*36e5:0)));
const addDay=(s,n)=>{const d=pd(s);d.setDate(d.getDate()+n);return ymd(d)};
const shortDay=s=>{const t=dayNow(),y=addDay(t,-1),m=addDay(t,1);return s==t?'I dag':s==y?'I går':s==m?'I morgen':pd(s).toLocaleDateString('da-DK',{weekday:'short',day:'numeric',month:'short'}).replace('.','').replace(/^./,c=>c.toUpperCase())};
const bot=p=>{const b=BOTS[p.bot]||BOTS.chef;return{id:p.bot||'chef',name:b[0],e:b[1],c:b[2]}};
const sameMatch=(l,p)=>l.some(x=>x.match==p.match);
const safeRank=p=>p.prob+50*Math.min(edge(p),0.05);
const settled=p=>p.status=='won'||p.status=='lost';
// bet365 "Byg væddemål"-ord: linje N,5 over = "Over N", under = "Under N+1"
function b365(p){
  const s=p.sel,m=s.match(/^(.*?)\s*(over|under)\s+(\d+),5\s+(hjørnespark|kort|mål)(\s+i kampen)?$/i);
  if(m){const who=m[1].trim(),ou=m[2].toLowerCase(),n=+m[3],mk=m[4].toLowerCase();
    const line=ou=='over'?'Over '+n:'Under '+(n+1);
    const mkt=mk=='hjørnespark'?'Hjørnespark':mk=='kort'?'Kort':'Antal mål';
    return mk=='mål'&&!who?`Antal mål: ${line}`:`${mkt}${who?' '+who:' begge hold'}: ${line}`;}
  return s;
}
function compute(all,date,lines){
  const todayAll=all.filter(p=>p.date==date&&LG.includes(p.league));
  // Frederik 26/12 12:45 (Championship lagt på samme dag kl. ca. 13:40): når spil tilføjes midt på dagen (p.addedAt, ms), bruger
  // de 3 sikreste, Tryg, Balance og Lucky Lotte ikke kampe, der allerede var gået i gang. Andre spil og kamp-kuponer viser stadig alt.
  const ADD=SPORT!='nba'?Math.max(0,...todayAll.map(p=>p.addedAt||0)):0;
  const cph=ms=>new Date(ms).toLocaleString('sv-SE',{timeZone:'Europe/Copenhagen'}).slice(0,16);
  const STARTED=new Set(ADD?todayAll.filter(p=>p.time&&`${p.date} ${p.time}`<=cph(ADD)).map(p=>p.match):[]);
  const today=STARTED.size?todayAll.filter(p=>!STARTED.has(p.match)):todayAll;
  // Frederik 25/12 15:46: spil der afhænger af en tvivlsom spiller (p.doubt, NBA fra 25/12) er ikke sikre: ikke i de 3 sikreste, Tryg eller Balance
  // 25/12 23:00 (hans "gøre dem endnu sikrere"): heller ikke bænkspillere med under 20 forventede minutter (p.lowmin, NBA), som ramte 53 % mod 69 % sagt
  let top=today.filter(p=>p.pick&&!p.doubt&&!p.lowmin).sort((a,b)=>b.prob-a.prob).slice(0,3);
  for(const p of today.filter(p=>!top.includes(p)&&!p.doubt&&!p.lowmin&&p.odds>=1.2&&p.odds<=1.6&&edge(p)>=-0.01).sort((a,b)=>b.prob-a.prob)){if(top.length>=3)break;if(!sameMatch(top,p))top.push(p)}
  for(const p of today.filter(p=>!top.includes(p)&&!p.doubt&&!p.lowmin&&p.odds>=1.2&&p.odds<=1.6).sort((a,b)=>b.prob-a.prob)){if(top.length>=3)break;if(!sameMatch(top,p))top.push(p.fill?p:Object.assign({},p,{fill:true}))}
  // Frederik 25/12 15:57: "de sikreste skal vel være dem med højest chance og tryg kuponen skal vel bare være de 3 sikreste lagt sammen".
  // Fra 25/12 (fodbold og NBA): de 3 spil med højest chance, højst ét pr. kamp (så de kan ligge på samme kupon), uden longshot-/værdispil,
  // annullerede spil, spillere der ikke starter og spil der afhænger af en tvivlsom spiller. Ved lige chance vælges den højeste odds.
  const HC=date>='2026-12-25';
  // Frederik 26/12 00:16-00:18 (fodbold, fra 26/12): "Er ikke så vild med du næsten kun bruger hjørnespark på fodbold kuponerne" og
  // "Det skal være mere blandet hvis du kan dog skal du ikke gå på kompromi med sikkerheden ihverfald ikke i dagens sikreste".
  // Dagens 3 sikreste er uændret de højeste chancer. Tryg og Balance tager en udgave med højst MCAP spil fra samme marked (samme bot),
  // når den har mindst MIXTOL af den sikreste kupons samlede chance; ellers beholdes den sikreste.
  const MCAP=SPORT!='nba'&&date>='2026-12-26'?2:0,MIXTOL=0.97;
  const capOK=(l,p,cap)=>!cap||l.filter(x=>x.bot==p.bot).length<cap;
  // Frederik 26/12 09:38: "synes bare stadig der rigtig mange med under hjørnespark. er der virkelig ikke andre gode odds fra de andre bots?"
  // 09:44 valgte han "Bland Lucky Lotte og Balance" (fodbold, fra 26/12): XC siger, hvor mange spil fra samme bot hver kupon højst må have. Kuponen med loftet
  // bruges altid, når den findes (uden MIXTOL); findes den ikke, bruges den sikreste. 0 = uændret.
  // Lucky Lotte 26/12 14:13: "Ift til lucky Lotte så vil jeg hellere køre med flere spil men med højere chance pr spil" (kortet: "Højst 4 pr. marked").
  // Med højst 2 pr. bot kunne 100-150 kun nås med 7 spil op til 2,00; med 4 kan den tage ca. 10 spil under 2,00.
  const XC=SPORT!='nba'&&date>='2026-12-26'?{top:0,tryg:0,bal:1,lucky:4}:{};
  if(HC){top=[];const ok=p=>p.bot!='longshot'&&!p.value&&!p.doubt&&!p.lowmin&&p.status!='void'&&!/^Starter ikke/.test(p.warn||'')&&p.odds>=1.15;
    for(const p of today.filter(ok).sort((a,b)=>b.prob-a.prob||b.odds-a.odds)){if(top.length>=3)break;if(!sameMatch(top,p)&&capOK(top,p,XC.top))top.push(p)}}
  const mix=[];for(const p of today.filter(p=>p.prob>=65&&p.odds>=1.2&&p.odds<=2.2&&edge(p)>=-0.01&&!top.some(t=>t.id==p.id)&&!sameMatch(top,p)).sort((a,b)=>safeRank(b)-safeRank(a))){if(mix.length>=6)break;if(!sameMatch(mix,p))mix.push(p)}
  const add=(l,arr,maxO)=>{for(const p of arr){if(l.length>=3)break;if(sameMatch(l,p)||l.includes(p))continue;if(maxO&&l.reduce((a,x)=>a*x.odds,1)>=maxO)break;l.push(p)}return l};
  const safeP=top.slice().sort((a,b)=>b.prob-a.prob);
  // Frederik 24/12 10:30: Tryg skal ramme med så stor chance som muligt, kun med de allersikreste spil, og samlet lande omkring odds 1,70-2,00.
  // Fra 24/12: spillene skal være en bots udvalgte spil for kampen (pick, mindst 72 %) eller have mindst 78 % (NBA: botten selv mindst 80 %),
  // odds 1,15-1,40 (udvalgte op til 1,60), højst ét spil pr. kamp. Af dem vælges de 2-4 spil med størst samlet chance og samlet odds 1,70-2,00
  // (ellers 1,60-2,10). Findes ingen, bruges den gamle regel. Tidligere dage beholder den kupon, siden viste dengang.
  const strictK1=(cap)=>{
    const okB=p=>p.bot!='longshot'&&!p.doubt&&!p.lowmin&&!p.value&&p.status!='void'&&!/^Starter ikke/.test(p.warn||'');
    const sure=p=>p.prob>=78&&p.odds<=1.4&&(p.model==null?SPORT!='nba':p.model>=80);
    const c0=today.filter(p=>okB(p)&&p.odds>=1.15&&((p.pick&&!p.fill&&p.prob>=72&&p.odds<=1.6)||sure(p)));
    const by={};for(const p of c0){const k=p.match+(cap?'|'+p.bot:'');(by[k]=by[k]||[]).push(p)}
    const c=[];for(const l of Object.values(by)){let b=-1;for(const p of l.sort((a,b)=>b.odds-a.odds||b.prob-a.prob))if(p.prob>b){c.push(p);b=p.prob}}
    c.sort((a,b)=>b.prob-a.prob);
    for(const [lo,hi] of [[1.7,2.0],[1.6,2.1]]){
      let best=null;const l=[];
      const rec=(i,o,ch)=>{if(l.length>=2&&o>=lo-1e-9&&o<=hi+1e-9&&(!best||ch>best.ch+1e-9||(Math.abs(ch-best.ch)<=1e-9&&o>best.o)))best={l:l.slice(),o,ch};
        if(l.length>=4||o>=lo-1e-9)return;for(let j=i;j<c.length;j++){const p=c[j];if(sameMatch(l,p)||!capOK(l,p,cap))continue;l.push(p);rec(j+1,o*p.odds,ch*p.prob/100);l.pop()}};
      rec(0,1,1);if(best)return best.l;
    }
    return null};
  // Frederik 25/12 22:10: "så gå tilbage til den gamle. den virkede bedre": Tryg bruger igen reglen fra 24/12 10:30 (samlet odds ca. 1,70-2,00)
  // på alle dage. De 3 sikreste er stadig de 3 spil med højest chance (HC ovenfor), så Tryg er ikke længere bare de 3 lagt sammen.
  const mixPick=(a,b)=>a&&b&&b.length&&kProb(b)>=MIXTOL*kProb(a)?b:a;
  const k1=(date>='2026-12-24'&&(XC.tryg&&strictK1(XC.tryg)||(MCAP?mixPick(strictK1(0),strictK1(MCAP)):strictK1(0))))||add([],safeP,1.8);
  let k2=add(add([],safeP.slice(0,1)),[...mix,...safeP.slice(1)],2.5);
  if(k1.length==k2.length&&k1.every(p=>k2.includes(p)))k2=[];
  // stor sikker kupon: de sikreste spil fra alle kampe, ingen vinduer (højst ét spil pr. hold pr. marked)
  const big=[];const key=p=>{const m=p.sel.match(/^(.*?)\s*(over|under|\d+\+)/i);return p.match+'|'+p.mkt+'|'+(m?m[1].trim().toLowerCase():p.sel)};
  // Frederik 22/12: den store kupon må ikke have de samme spil som den trygge kupon (heller ikke samme spiller/hold i samme marked)
  // Frederik 24/12 00:22: bet365 lader ikke to spil fra samme kamp stå på samme kupon, så Stor sikker har højst ét spil pr. kamp.
  // Gælder fra 23/12; tidligere dage beholder den kupon, siden viste dengang. (against() bruges ikke længere her.)
  // Tidligere regel 24/12 00:02: flere spil fra samme kamp er fint, så længe to spil ikke går imod hinanden:
  // højst ét spil pr. spiller/hold pr. marked (key), resultat-/handicapspil i samme kamp skal holde med samme hold,
  // og et over-spil og et under-spil i samme marked og kamp må ikke blandes, når det ene gælder hele kampen.
  const fam=p=>p.mkt.replace(/^Alternativ[t]? /i,'').toLowerCase();
  const SIDE=/^(resultat|kampresultat|dobbeltchance|vinder|handicap)/;
  const side=s=>/ eller .+ vinder$/i.test(s)?'*':s.replace(/\s+(vinder|eller uafgjort|[+-]\d+(?:[.,]\d+)?)$/i,'').trim().toLowerCase();
  const dir=p=>/\bunder\b|: nej$/i.test(p.sel)?'u':/\bover\b|\d\+|: ja$/i.test(p.sel)?'o':'';
  const subj=p=>{const m=p.sel.match(/^(.*?)\s*(over|under|\d+\+)/i);const w=m?m[1].trim().toLowerCase():'';return !w||/^begge hold/.test(w)?'':w};
  const against=(a,b)=>a.match==b.match&&(SIDE.test(fam(a))&&SIDE.test(fam(b))?(side(a.sel)!=side(b.sel)||side(a.sel)=='*'):fam(a)==fam(b)&&dir(a)&&dir(b)&&dir(a)!=dir(b)&&(subj(a)==''||subj(b)==''||subj(a)==subj(b)));
  for(const p of today.filter(p=>p.prob>=70&&p.odds>=1.15&&p.odds<=1.7).sort((a,b)=>b.prob-a.prob)){if(big.length>=8)break;if((date>='2026-12-23'?sameMatch(big,p):big.some(x=>key(x)==key(p)))||k1.some(x=>x.id==p.id||key(x)==key(p)))continue;big.push(p)}
  if(big.length<3)big.length=0;  // under 3 spil er det ikke en stor kupon
  const rest=todayAll.filter(p=>!top.some(t=>t.id==p.id)&&!mix.includes(p)).sort((a,b)=>b.prob-a.prob);
  // Frederik 25/12 00:11: "Andre spil i dag" må ikke have spil, der går imod hinanden (fx både Aston Villa vinder og Chelsea vinder,
  // det viser bare at vi ingen ide har om hvem der vinder). Det sikreste af to modstridende spil bliver stående, det andet fjernes.
  // Samme regel som against(): resultat-/handicapspil i samme kamp skal holde med samme hold, og over og under i samme marked må ikke blandes.
  const others=[];for(const p of [...mix,...rest].sort((a,b)=>b.prob-a.prob))if(!(date>='2026-12-26'&&p.lowmin)&&!others.some(x=>against(x,p)))others.push(p);
  // "Andre spil i dag" viser højst 20 spil; med standardsorteringen (sikreste) er det disse 20
  const andre=others.slice(0,20);

  // ---- Frederik 25/12 00:11: flere kuponer. Gælder fra 25/12; tidligere dage beholder de kuponer, siden viste dengang. ----
  const NEWK=date>='2026-12-25';
  if(NEWK)big.length=0;  // Frederik 25/12 15:14: "stor sikkerhed skal byttes ud med en lucky lotte kupon"
  const legOK=p=>p.status!='void'&&!/^Starter ikke/.test(p.warn||'')&&p.odds>=1.15&&p.prob>0;
  // Højst ét spil pr. kamp (bet365 tillader ikke to spil fra samme kamp på en almindelig kupon). Vælger de spil, der giver størst
  // samlet chance (chancerne ganget), med samlet odds mellem lo og hi og nmin-nmax spil. Dynamisk programmering over kampene.
  const accaDP=(cands,lo,hi,nmin,nmax,cap)=>{
    const run=trk=>{
      const by={};for(const p of cands)(by[p.match]=by[p.match]||[]).push(p);
      // pr. kamp kun spil, hvor intet andet spil har både højere odds og højere chance (med markedsloft: hver for sig for det sporede marked og resten)
      // (højst 10 pr. kamp, jævnt fordelt på odds, så siden ikke bliver langsom på NBA-dage med 1.000+ spil)
      const thin=f=>f.length<=10?f:Array.from({length:10},(_,i)=>f[Math.round(i*(f.length-1)/9)]);
      const front=l=>{l.sort((a,b)=>b.odds-a.odds||b.prob-a.prob);const f=[];let mp=-1;for(const p of l)if(p.prob>mp){f.push(p);mp=p.prob}return thin(f)};
      const G=Object.values(by).map(l=>trk?[...front(l.filter(p=>p.bot==trk)),...front(l.filter(p=>p.bot!=trk))]:front(l));
      const nx=Math.min(nmax,G.length);if(nx<nmin)return[];
      const C=trk?cap+1:1,R=0.004,B=Math.floor(Math.log(hi)/R)+2,NEG=-1e18,S=C*B;let dp=new Float64Array((nx+1)*S).fill(NEG);dp[0]=0;const back=[];
      for(const g of G){const nd=dp.slice(),bk=new Int16Array((nx+1)*S);const lb=g.map(p=>Math.round(Math.log(p.odds)/R)),lp=g.map(p=>Math.log(p.prob/100)),tc=g.map(p=>trk&&p.bot==trk?1:0);
        for(let n=0;n<nx;n++)for(let c=0;c<C;c++)for(let b=0;b<B;b++){const v=dp[n*S+c*B+b];if(v<=NEG/2)continue;
          for(let i=0;i<g.length;i++){const b2=b+lb[i],c2=c+tc[i];if(b2>=B||c2>=C)continue;const w=v+lp[i],k=(n+1)*S+c2*B+b2;if(w>nd[k]){nd[k]=w;bk[k]=i+1}}}
        back.push(bk);dp=nd}
      const fin=[],b0=Math.max(0,Math.ceil(Math.log(lo)/R)-3);
      for(let n=nmin;n<=nx;n++)for(let c=0;c<C;c++)for(let b=b0;b<B;b++){const v=dp[n*S+c*B+b];if(v>NEG/2)fin.push([v,n,c,b])}
      fin.sort((x,y)=>y[0]-x[0]);
      for(const [,n0,c0,bb0] of fin.slice(0,200)){let n=n0,c=c0,b=bb0;const l=[];
        for(let gi=G.length-1;gi>=0;gi--){const i=back[gi][n*S+c*B+b];if(i){const p=G[gi][i-1];l.push(p);n--;if(trk&&p.bot==trk)c--;b-=Math.round(Math.log(p.odds)/R)}}
        const o=kOdds(l);if(o>=lo-1e-9&&o<=hi+1e-9)return l.reverse()}
      return[]};
    // cap: højst cap spil fra samme marked (bot). Bryder den sikreste kupon loftet, regnes den om med et ekstra tal for det marked.
    const over=l=>{const n={};for(const p of l)n[p.bot]=(n[p.bot]||0)+1;return Object.keys(n).find(k=>n[k]>cap)};
    let l=run(null);if(!cap)return l;
    const bad=over(l);if(!bad)return l;l=run(bad);return over(l)?[]:l};
  // Frederik 26/12 13:17 (Lucky Lotte ca. 100-150, "større chance for hver"): accaDP kan kun holde loftet for ét marked ad gangen, så med 16 kampe
  // fandt den først en kupon ved loft 2,80 pr. spil (kun hjørnespark var billigst). accaPen giver de markeder, der har for mange spil, et lille
  // strafpoint og regner om, til højst cap spil pr. marked (bot) holder. Bruges kun til Lucky Lotte fra 26/12, når accaDP ikke finder noget.
  const accaPen=(cands,lo,hi,nmin,nmax,cap)=>{
    const by={};for(const p of cands)(by[p.match]=by[p.match]||[]).push(p);
    const front=l=>{l.sort((a,b)=>b.odds-a.odds||b.prob-a.prob);const f=[];let mp=-1;for(const p of l)if(p.prob>mp){f.push(p);mp=p.prob}return f.length<=4?f:Array.from({length:4},(_,i)=>f[Math.round(i*(f.length-1)/3)])};
    const G=Object.values(by).map(l=>{const bb={};for(const p of l)(bb[p.bot]=bb[p.bot]||[]).push(p);return Object.values(bb).flatMap(front)});
    const nx=Math.min(nmax,G.length);if(nx<nmin)return[];
    const R=0.01,B=Math.floor(Math.log(hi)/R)+2,NEG=-1e18,pen={},LB=G.map(g=>g.map(p=>Math.round(Math.log(p.odds)/R)));
    let best=null;for(let it=0;it<40;it++){
      let dp=new Float64Array((nx+1)*B).fill(NEG);dp[0]=0;const back=[];
      for(let gi=0;gi<G.length;gi++){const g=G[gi],lb=LB[gi],lp=g.map(p=>Math.log(p.prob/100)-(pen[p.bot]||0)),nd=dp.slice(),bk=new Int16Array((nx+1)*B);
        for(let n=0;n<nx;n++)for(let b=0;b<B;b++){const v=dp[n*B+b];if(v<=NEG/2)continue;for(let i=0;i<g.length;i++){const b2=b+lb[i];if(b2>=B)continue;const w=v+lp[i],k=(n+1)*B+b2;if(w>nd[k]){nd[k]=w;bk[k]=i+1}}}
        back.push(bk);dp=nd}
      const b0=Math.max(0,Math.ceil(Math.log(lo)/R)-2),fin=[];
      for(let n=nmin;n<=nx;n++)for(let b=b0;b<B;b++){const v=dp[n*B+b];if(v>NEG/2)fin.push([v,n,b])}
      fin.sort((x,y)=>y[0]-x[0]);let got=null;
      for(const [,n0,bb0] of fin.slice(0,100)){let n=n0,b=bb0;const l=[];for(let gi=G.length-1;gi>=0;gi--){const i=back[gi][n*B+b];if(i){l.push(G[gi][i-1]);n--;b-=LB[gi][i-1]}}
        const o=kOdds(l);if(o>=lo-1e-9&&o<=hi+1e-9){got=l.reverse();break}}
      if(!got)return best||[];
      const cnt={};for(const p of got)cnt[p.bot]=(cnt[p.bot]||0)+1;const ov=Object.keys(cnt).filter(k=>cnt[k]>cap);
      if(!ov.length){const sc=got.reduce((a,p)=>a+Math.log(p.prob/100),0);if(!best||sc>best.sc){best=got;best.sc=sc}}
      const st=0.3/(1+it/4);for(const k of new Set([...Object.keys(pen),...Object.keys(cnt)]))pen[k]=Math.max(0,(pen[k]||0)+st*((cnt[k]||0)-cap))}
    return best||[]};
  // Balance (Frederik 25/12): ca. 3 spil, samlet odds 3,50-4,00, så sikker som muligt
  let bal=[];
  if(NEWK){const c=today.filter(p=>legOK(p)&&p.bot!='longshot'&&!p.doubt&&!p.lowmin);bal=accaDP(c,3.5,4.0,3,4);if(!bal.length)bal=accaDP(c,3.5,4.0,2,5);
    if(XC.bal&&bal.length){let mb=accaDP(c,3.5,4.0,3,4,XC.bal);if(!mb.length)mb=accaDP(c,3.5,4.0,2,5,XC.bal);if(mb.length)bal=mb}
    else if(MCAP&&bal.length){let mb=accaDP(c,3.5,4.0,3,4,MCAP);if(!mb.length)mb=accaDP(c,3.5,4.0,2,5,MCAP);bal=mixPick(bal,mb)}}
  // Lucky Lotte (Frederik 25/12): samlet odds 200+, "men stadig så sikker som muligt ift til oddset". Bruger også alle de linjer,
  // aftenkørslen har læst (data/lines/{dato}.json), så der er spil med højere odds at vælge imellem.
  let lucky=[],L=[];
  if(NEWK){const seen=new Set(today.map(p=>p.match+'|'+p.sel));
    L=(lines||[]).filter(x=>x&&x.match&&x.sel&&x.odds&&x.prob&&!seen.has(x.match+'|'+x.sel)).map((x,i)=>Object.assign({},x,{id:x.id||'line-'+date+'-'+i,date,league:x.league||'',status:x.status&&x.status!='open'?x.status:x.y===1?'won':x.y===0?'lost':'open',
      why:x.why||`${(BOTS[x.bot]||BOTS.chef)[0]} giver ${Math.round(x.prob)} % for dette spil, og bet365 giver odds ${dk(x.odds)}.`}));
    const LC=[...today,...L].filter(p=>legOK(p)&&LG.includes(p.league||LG[0])&&!STARTED.has(p.match));
    // Frederik 26/12 08:57: "det skal hellere være flere sikre spil" (kuponen var 3 kortspil til 4,50-8,00). Fra 26/12 nås 200+ med
    // så korte odds pr. spil som muligt: det længste spil skal være så kort som muligt (loftet hæves trinvis, til 200-300 kan nås),
    // og blandt dem vælges den største samlede chance. Ingen spil med doubt og ingen Lucky Lotte-singler.
    if(date>='2026-12-26'){const C2=LC.filter(p=>!p.doubt&&!p.lowmin&&p.bot!='longshot');
      // Frederik 26/12 13:16: "giver det så ikke bedre at have 100 ods men med større chance for hver", 13:17 valgte han ca. 100-150 (fra 26/12).
      const CAPS=[1.5,1.6,1.7,1.8,1.9,2,2.1,2.2,2.35,2.5,2.65,2.8,3,3.25,3.5,4,5,99];
      const tryCap=cap=>{const c=C2.filter(p=>p.odds<=cap);let l=accaDP(c,100,150,2,15,XC.lucky);if(!l.length&&XC.lucky)l=accaPen(c,100,150,2,15,XC.lucky);return l};
      let a=0,b=CAPS.length-1;while(a<=b){const m=(a+b)>>1,l=tryCap(CAPS[m]);if(l.length){lucky=l;b=m-1}else a=m+1}}
    else lucky=accaDP(LC,200,300,2,15)}
  // Kamp-kuponer (Frederik 25/12): til dagens største kampe, så man kan se én kamp og følge med. Samlet ca. 3+, spil fra samme kamp,
  // som bygges under "Byg væddemål". Ingen spil der går imod hinanden. Fodbold: højst ét spil pr. marked (bot), NBA: højst to pr. bot og
  // aldrig samme spiller to gange. NBA's Byg væddemål har kun point, rebounds, assists, 3'ere og kamp-/holdspil (tjekket 24/12).
  const NBA_BB=new Set(['point','rebound','assist','trepoint','vinder','handicap','total']);
  const bbOK=p=>legOK(p)&&p.bot!='longshot'&&(SPORT!='nba'||(NBA_BB.has(p.bot)&&!/^Alternativ/i.test(p.mkt)))&&!(SPORT!='nba'&&p.bot=='offside');
  // samme regler som against()/key()/subj(), men regnet én gang pr. spil (NBA-dage har 100+ spil pr. kamp)
  const MC=new Map(),mt=p=>{let m=MC.get(p);if(!m){const f=fam(p);m={k:key(p),f,sd:SIDE.test(f),si:side(p.sel),d:dir(p),sj:subj(p),b:FUN&&SPORT!='nba'&&/\d\+ skud på mål$/.test(p.sel)?'spiller':p.bot||'chef'};MC.set(p,m)}return m};
  const agM=(a,b)=>a.sd&&b.sd?(a.si!=b.si||a.si=='*'):a.f==b.f&&a.d&&b.d&&a.d!=b.d&&(a.sj==''||b.sj==''||a.sj==b.sj);
  const clash=(l,p)=>{const q=mt(p);let nb=0;for(const x of l){const m=mt(x);if(x.id==p.id||m.k==q.k||agM(m,q)||(m.sd&&q.sd)||(m.sj&&m.sj==q.sj))return true;if(m.b==q.b)nb++}
    return nb>=(SPORT=='nba'?2:1)};
  // Frederik 26/12 12:28: "villa leeds giver kun 2.10 i byg væddemål" (siden viste ca. 2,55). bet365 prissætter spil fra samme kamp samlet:
  // hænger spillene sammen (holder Villa mindst uafgjort, scorer de næsten altid), bliver prisen lavere og chancen højere end spillene
  // ganget sammen. Fra 26/12 (fodbold) regnes det med: hvor ofte spillene gik hjem SAMMEN i 17.111 kampe (football-data 2021-27, 10 ligaer:
  // mål, hjørnespark, skud på mål og kort, data/corr_hist.txt) i forhold til hver for sig. Samlet chance = chancerne ganget x den faktor,
  // anslået bet365-pris = odds ganget / samme faktor. Spillerspil (skud på mål/kort for én spiller) findes ikke i data og regnes som uafhængige.
  const COR=date>='2026-12-26'&&SPORT!='nba'&&HIST;
  const hv=(v,i)=>{const H=HIST;switch(v){case'tg':return H.hg[i]+H.ag[i];case'gd':return H.hg[i]-H.ag[i];case'bt':return Math.min(H.hg[i],H.ag[i]);
    case'tc':return H.hc[i]+H.ac[i];case'ts':return H.hs[i]+H.as[i];case'tk':return H.hk[i]+H.ak[i];case'bk':return Math.min(H.hk[i],H.ak[i]);case'ad':return Math.abs(H.hg[i]-H.ag[i]);default:return H[v][i]}};
  const legEv=p=>{const s=p.sel,[Hn,An]=(p.match||'').split(' – '),ti=t=>t==Hn?0:t==An?1:-1;let m;const BIG=99;
    if((m=s.match(/^(.+) vinder$/))&&ti(m[1])>=0)return ti(m[1])?{v:'gd',lo:-BIG,hi:-1}:{v:'gd',lo:1,hi:BIG};
    if(((m=s.match(/^(.+) eller uafgjort$/))||(m=s.match(/^Uafgjort eller (.+)$/)))&&ti(m[1])>=0)return ti(m[1])?{v:'gd',lo:-BIG,hi:0}:{v:'gd',lo:0,hi:BIG};
    if(s=='Uafgjort')return{v:'gd',lo:0,hi:0};if(s==Hn+' eller '+An||s==An+' eller '+Hn)return{v:'ad',lo:1,hi:BIG};
    if(s=='Begge hold scorer: ja')return{v:'bt',lo:1,hi:BIG};if(s=='Begge hold scorer: nej')return{v:'bt',lo:0,hi:0};
    if(s=='Begge hold får et kort: ja')return{v:'bk',lo:1,hi:BIG};if(s=='Begge hold får et kort: nej')return{v:'bk',lo:0,hi:0};
    const ou=(o,n)=>o.toLowerCase()=='over'?{lo:n+1,hi:BIG}:{lo:0,hi:n};
    if((m=s.match(/^(Over|Under) (\d+),5 (mål|hjørnespark i kampen|kort|skud på mål i kampen)$/)))return{v:{'mål':'tg','hjørnespark i kampen':'tc','kort':'tk','skud på mål i kampen':'ts'}[m[3]],...ou(m[1],+m[2])};
    if((m=s.match(/^(.+) (over|under) (\d+),5 (mål|hjørnespark|kort|skud på mål)$/))&&ti(m[1])>=0)
      return{v:{'mål':['hg','ag'],'hjørnespark':['hc','ac'],'kort':['hk','ak'],'skud på mål':['hs','as']}[m[4]][ti(m[1])],...ou(m[2],+m[3])};
    return null};
  const BSC=new Map(),bits=p=>{if(BSC.has(p))return BSC.get(p);const e=COR?legEv(p):null;let r=null;
    if(e){const n=HIST.n,w=new Uint32Array((n+31)>>5);let k=0;for(let i=0;i<n;i++){const x=hv(e.v,i);if(x>=e.lo&&x<=e.hi){w[i>>5]|=1<<(i&31);k++}}if(k>=50)r={w,k}}
    BSC.set(p,r);return r};
  const pc=x=>{x-=(x>>>1)&0x55555555;x=(x&0x33333333)+((x>>>2)&0x33333333);return(((x+(x>>>4))&0x0F0F0F0F)*0x01010101)>>>24};
  const bestIn=(c,mn,mx,lo,hi)=>{let b=null;const l=[];
    // uden COR: chancer og odds ganges som før. Med COR: hvert nyt spil giver chance x (andel af historiske kampe, hvor det også gik hjem,
    // blandt dem hvor de tidligere spil gik hjem) / (andel hvor det gik hjem i alt); odds ganges med spillets odds x chance / den faktor.
    const rec=(i,o,ch,w,k)=>{if(l.length>=mn&&o>=lo-1e-9&&o<=hi+1e-9&&(!b||ch>b.ch+1e-9||(Math.abs(ch-b.ch)<=1e-9&&o>b.o)))b={l:l.slice(),o,ch};
      if(l.length>=mx||o>hi*(COR?1.4:1)||(b&&ch<=b.ch))return;
      for(let j=i;j<c.length;j++){const p=c[j];if(clash(l,p))continue;const pr=p.prob/100,bt=COR?bits(p):null;let q=pr,w2=w,k2=k;
        if(bt){if(w){w2=new Uint32Array(w.length);k2=0;for(let t=0;t<w.length;t++){const v=w[t]&bt.w[t];w2[t]=v;if(v)k2+=pc(v)}
            q=Math.min(1,pr*(k2/k)/(bt.k/HIST.n))}else{w2=bt.w;k2=bt.k}}
        l.push(p);rec(j+1,o*p.odds*pr/q,ch*q,w2,k2);l.pop()}};
    rec(0,1,1,null,0);if(b){b.l.o=b.o;b.l.ch=b.ch}return b?b.l:[]};
  const BIG=SPORT=='nba'?['lakers','warriors','celtics','knicks','nuggets','thunder','cavaliers','76ers','bucks','mavericks','spurs','rockets','timberwolves','heat','suns','clippers']
    :['real madrid','barcelona','atlético','atletico','man city','manchester city','arsenal','liverpool','chelsea','man utd','manchester united','tottenham','newcastle','aston villa','bayern','dortmund','leverkusen','inter','milan','juventus','napoli','roma','psg','paris','marseille'];
  const LGW={'Champions League':6,'Premier League':5,'La Liga':4,'Serie A':3,'Bundesliga':3,'Europa League':2,'Ligue 1':2,'Championship':2,'Conference League':1,'NBA':3};
  // Frederik 26/12 09:50: "også ift til kamp kuponer på enkelte kampe. De må gerne være sjove og følge med i. og der er under odds
  // bare ikke særlig underholdene". Fra 26/12 bruger kamp-kuponer kun spil, man kan følge og juble over: ingen under- eller nej-spil,
  // ingen tacklinger eller offside og ingen spil med doubt. Ud over dagens spil bruges alle linjer, aftenkørslen har læst for kampen.
  const FUN=date>='2026-12-26';
  // Frederik 26/12 10:30 ("Kig på alt og se om vi kan lave forbedringer til i dag"): spillerspil på spillere uden faste minutter (p.lowmin:
  // fodbold under 450 PL-minutter eller 3 starter i år, NBA under 20 forventede minutter) kommer heller ikke i Lucky Lotte, kamp-kuponerne
  // eller "Andre spil i dag". Fx stod Floyd Samba (0 PL-minutter i år) i Newcastle-City-kuponen til 66 %, fordi vores loft kun virker på faste spillere.
  const funOK=p=>!FUN||(dir(p)!='u'&&p.bot!='tackle'&&p.bot!='offside'&&!p.doubt&&!p.lowmin);
  let kamp=[];
  if(NEWK){const ms=[...new Set(todayAll.map(p=>p.match))].map(m=>{const b=todayAll.filter(p=>p.match==m);const lm=m.toLowerCase();
      return{match:m,league:b[0].league,time:b[0].time,ts:b[0].ts,bets:b,score:2*BIG.filter(t=>lm.includes(t)).length+(LGW[b[0].league]||1)+b.length/100}}).sort((x,y)=>y.score-x.score);
    // de største kampe først; stop ved 3 kamp-kuponer
    // Frederik 26/12 12:45: forsiden (3 sikreste, Tryg, Balance, Lucky) er på tværs af alle ligaer, men i kamp-kuponerne skal man kunne
    // vælge liga. Fra 26/12 laves derfor op til 3 kamp-kuponer pr. liga (før: 3 i alt).
    const PL3=date>='2026-12-26',nL={};
    for(const k of ms){if(PL3?(nL[k.league]||0)>=3:kamp.length>=3)continue;
      const allB=[...k.bets,...(FUN?L.filter(x=>x.match==k.match):[])];
      const c=allB.filter(p=>bbOK(p)&&funOK(p)&&p.prob>=55&&p.odds<=2.5).sort((x,y)=>y.prob-x.prob).slice(0,FUN?40:24);
      // Frederik 26/12 12:21: "hvad hvis jeg sagde 2.5 -4", 12:22 valgte han "Ja, 2,5-4 med mindst 3 spil". Fra 26/12: 3-4 spil, samlet 2,5-4
      // (ellers 2,5-4,5). Lavere odds giver højere chance, så kuponerne lander typisk omkring 2,5 (26/12: ca. 31 % mod ca. 26 % ved 3-4).
      const K26=date>='2026-12-26',KN=K26?3:2,KLO=K26?2.5:3.0,KLO2=K26?2.5:2.8;
      let l=bestIn(c,KN,4,KLO,4.0);if(!l.length)l=bestIn(c,KN,4,KLO2,4.5);
      // Frederik 26/12 10:22: "Er den ikke dårlig hvis der størst chance for de andre Aston villa vinder" (kuponen havde Uafgjort eller Leeds).
      // 10:23 valgte han "Ja, hold med favoritten". Fra 26/12: holder kuponen med underdog (eller uafgjort), bruges den bedste udgave uden det,
      // når den koster under 1 point chance.
      if(FUN){const w=allB.filter(p=>/ vinder$/.test(p.sel)&&!/ eller /.test(p.sel)).sort((x,y)=>y.prob-x.prob),fav=w.length?w[0].sel.replace(/ vinder$/,''):null;
        const dog=p=>fav&&(p.sel=='Uafgjort'||(/ vinder$/.test(p.sel)&&!/ eller /.test(p.sel)&&p.sel!=fav+' vinder')||(/^Uafgjort eller /.test(p.sel)&&p.sel!='Uafgjort eller '+fav)||(/ eller uafgjort$/.test(p.sel)&&p.sel!=fav+' eller uafgjort'));
        if(l.some(dog)){const c2=c.filter(p=>!dog(p));let l2=bestIn(c2,KN,4,KLO,4.0);if(!l2.length)l2=bestIn(c2,KN,4,KLO2,4.5);if(l2.length&&l2.ch>=l.ch-0.01)l=l2}}
      if(l.length)nL[k.league]=(nL[k.league]||0)+1;if(l.length)kamp.push({match:k.match,league:k.league,time:k.time,ts:k.ts,legs:l,score:k.score,odds:COR?l.o:kOdds(l),prob:COR?l.ch:kProb(l),cor:!!COR})}
    kamp.sort(byTime)}
  const kick=tm(todayAll.slice().sort(byTime)[0]||{});
  const matches=[...new Set(todayAll.map(p=>p.match))].map(m=>{const b=todayAll.filter(p=>p.match==m).sort((a,c)=>c.prob-a.prob);return{match:m,league:b[0].league,time:b[0].time,ts:b[0].ts,bets:b}}).sort(byTime);
  // score 1-10 (samme som forsiden)
  const safe=todayAll.filter(p=>p.prob>=65&&p.odds>=1.2&&p.odds<=2.2&&edge(p)>=-0.01);const best=safe.slice().sort((a,b)=>b.prob-a.prob).slice(0,6);const avg=best.length?best.reduce((a,p)=>a+p.prob,0)/best.length:0;
  let sc=1+9*Math.max(0,Math.min(1,(avg-60)/30))*Math.min(1,best.length/6);sc=Math.max(1,Math.min(10,Math.round(sc)));
  const scoreLbl=sc<=3?'Svag dag':sc<=6?'Middel dag':sc<=8?'God dag':'Topdag';
  // fra 25/12 er Balance den nye 3,50-4,00-kupon
  if(NEWK){k2=bal;if(k1.length==k2.length&&k1.every(p=>k2.includes(p)))k2=[]}
  return{date,today:todayAll,top,mix,k1,k2,big,rest,others,andre,lucky,kamp,matches,kick,score:sc,scoreLbl,safeN:safe.length,avg};
}
function kStatus(l){if(!l.length)return'';if(l.some(p=>p.status=='lost'))return'lost';if(l.every(p=>p.status=='won'||p.status=='void'))return'won';return'open'}
let HIST=null;
function kOdds(l){return l.reduce((a,p)=>a*p.odds,1)}
function kProb(l){return l.reduce((a,p)=>a*p.prob/100,1)}
function record(list){const s=list.filter(settled);const w=s.filter(p=>p.status=='won').length;const u=s.reduce((a,p)=>a+(p.status=='won'?p.odds-1:-1),0);return{n:s.length,w,u,pct:s.length?Math.round(100*w/s.length):0}}
async function load(){
  const base=location.pathname.includes('/designs/')?'../':'';
  const [raw,cards]=await Promise.all(['picks','cards'].map(f=>fetch(base+'data/'+f+'.json?v='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():[]).catch(()=>[])));
  const all=raw.filter(p=>LG.includes(p.league));
  const dates=[...new Set(all.map(p=>p.date))].sort();
  const T=dayNow(),tomorrow=addDay(T,1);
  const q=new URLSearchParams(location.search).get('d');
  // Frederik 22/12: siden starter altid på i dag (fodbold og NBA); andre dage vælges i dagvælgeren
  const date=q&&/^\d{4}-\d{2}-\d{2}$/.test(q)&&q<=T?q:T;  // ingen dage frem i tiden
  // Lucky Lotte kan også bruge alle de linjer, aftenkørslen har læst for dagen (data/lines/{dato}.json, fodbold fra 25/12)
  // NBA har sin egen linjefil (data/lines/nba-{dato}.json, fra 25/12), som NBA-kørslen skriver med build_picks --lines
  // historiske kampstatistikker til kamp-kuponernes samlede pris (fodbold fra 26/12, se bestIn)
  if(SPORT!='nba'&&!HIST&&date>='2026-12-26'){const t=await fetch(base+'data/corr_hist.txt').then(r=>r.ok?r.text():'').catch(()=>'');const rows=t.split('\n').filter(x=>x.length==8);
    if(rows.length>1000){const n=rows.length,C=[...Array(8)].map(()=>new Int8Array(n));rows.forEach((x,i)=>{for(let j=0;j<8;j++)C[j][i]=parseInt(x[j],36)});
      HIST={n,hg:C[0],ag:C[1],hc:C[2],ac:C[3],hs:C[4],as:C[5],hk:C[6],ak:C[7]}}}
  const lines=await fetch(base+'data/lines/'+(SPORT=='nba'?'nba-':'')+date+'.json?v='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():[]).catch(()=>[]);
  const days=dates.map(d=>compute(all,d,d==date?lines:null));
  const cur=days.find(d=>d.date==date)||compute(all,date,lines);
  const past=days.filter(d=>d.date<date||d.today.every(settled));
  const hist=days.filter(d=>d.today.some(settled)).map(d=>({date:d.date,safe:record(d.top),mix:record(d.mix),tryg:kStatus(d.k1),big:kStatus(d.big),bigOdds:kOdds(d.big),trygOdds:kOdds(d.k1)}));
  const safeAll=record(days.flatMap(d=>d.top));const mixAll=record(days.flatMap(d=>d.mix));
  const trygDays=hist.filter(h=>h.tryg=='won'||h.tryg=='lost');const trygW=trygDays.filter(h=>h.tryg=='won').length;
  // Frederik 22/12: botternes resultater tæller kun deres sikre spil (mindst 60 % chance, odds 1,20-2,20, NBA fra 1,15). Værdispil og lange odds er ikke med.
  const SAFE_LO=SPORT=='nba'?1.15:1.2,safeBet=p=>!p.value&&p.bot!='longshot'&&p.prob>=60&&p.odds>=SAFE_LO&&p.odds<=2.2;
  // Frederik 24/12 09:52: botterne vurderes kun på de spil, der faktisk kom på forsiden
  // (Dagens 3 sikreste, bedste sikre spil, kuponerne Tryg, Balance og Stor sikker, og de 20 i "Andre spil i dag" (24/12 09:59)),
  // ikke på alle spil de har regnet på.
  const shown=new Set();for(const d of days)for(const p of [...d.top,...d.mix,...d.k1,...d.k2,...d.big,...d.andre,...d.lucky,...d.kamp.flatMap(k=>k.legs)])shown.add(p.id);
  const botRec={},botAll={};for(const p of all.filter(settled)){const b=p.bot||'chef';botAll[b]=(botAll[b]||0)+1;if(shown.has(p.id))(botRec[b]=botRec[b]||[]).push(p)}
  const bots=Object.entries(BOTS).filter(([id,b])=>id=='chef'||(b[3]||'fodbold')==SPORT).map(([id,b])=>{const r=record(botRec[id]||[]);const ex=(botRec[id]||[]).reduce((a,p)=>a+p.prob/100,0);return{id,name:b[0],e:b[1],c:b[2],...r,allN:botAll[id]||0,exp:r.n?Math.round(100*ex/r.n):0,todayN:cur.today.filter(p=>p.bot==id).length}}).filter(b=>b.n||b.todayN||b.allN);
  const roster=Object.entries(BOTS).filter(([id,b])=>(b[3]||'fodbold')==SPORT).map(([id,b])=>({id,name:b[0],e:b[1]}));
  const yellow=SPORT=='nba'?[]:cards.filter(c=>c.date==date).sort((a,b)=>b.prob-a.prob).slice(0,10);
  return{...cur,sport:SPORT,dates,days,hist,safeAll,mixAll,trygW,trygN:trygDays.length,bots,roster,yellow,all};
}
function betText(l){return l.map((p,i)=>`${i+1}. ${p.match}: ${b365(p)} @ ${dk(p.odds)}`).join('\n')}
function copy(l,btn){const t=betText(l);(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{if(btn){const o=btn.textContent;btn.textContent='Kopieret ✓';setTimeout(()=>btn.textContent=o,1600)}}).catch(()=>prompt('Kopiér kuponen:',t))}
const RES={won:'✓ Vundet',lost:'✗ Tabt',void:'Annulleret',open:''};
window.KK={dayNow,load,esc,dk,edge,bot,b365,dayName,shortDay,kStatus,kOdds,kProb,record,copy,betText,RES,SPORT,tm,
  pct:p=>Math.round(p.prob)+' %',val:p=>{const e=edge(p);return(e>=0?'+':'')+dk(e*100,1)+' %'},
  fair:p=>dk(100/p.prob),
  rg:'18+ · Spil ansvarligt. Vi giver statistik, ikke garantier. Brug for hjælp: StopSpillet 70 22 28 25 (gratis og anonymt) · <a href="https://www.spillemyndigheden.dk/rofus">ROFUS</a>'};
})();
