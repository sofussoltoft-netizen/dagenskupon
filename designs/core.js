/* Kupon Klubben – fælles datalag til designforslagene (22/12).
   Samme regler som forsiden: 3 sikreste, op til 6 bedste sikre spil, tryg + balance-kupon.
   Værdi-spil måles ikke længere og vises ikke. */
(function(){
const BOTS={hjorne:['Hjørne-Henning','🚩','#8fd3ff'],resultat:['Resultat-Rikke','🏆','#ffd60a'],mal:['Mål-Mads','⚽','#3ddc84'],skud:['Skarpe Søren','🎯','#ff9f1c'],kort:['Kort-Karl','🟨','#f4c430'],tackle:['Tackle-Tage','🦵','#e5383b'],offside:['Offside-Ole','🚫','#b28dff'],longshot:['Lucky Lotte','🚀','#ff6bcb'],chef:['Chef-Bent','🧠','#ffffff']};
const LEAGUES=['Premier League','La Liga','Serie A','Bundesliga','Ligue 1','Champions League','Europa League','Conference League'];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dk=(x,d=2)=>Number(x).toFixed(d).replace('.',',');
const edge=p=>p.prob/100*p.odds-1;
const ymd=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const pd=s=>{const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
const dayName=s=>pd(s).toLocaleDateString('da-DK',{weekday:'long',day:'numeric',month:'long'}).replace(/^./,c=>c.toUpperCase());
const shortDay=s=>{const t=ymd(new Date()),y=ymd(new Date(Date.now()-864e5)),m=ymd(new Date(Date.now()+864e5));return s==t?'I dag':s==y?'I går':s==m?'I morgen':pd(s).toLocaleDateString('da-DK',{weekday:'short',day:'numeric',month:'short'}).replace('.','').replace(/^./,c=>c.toUpperCase())};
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
function compute(all,date){
  const today=all.filter(p=>p.date==date&&LEAGUES.includes(p.league));
  let top=today.filter(p=>p.pick).sort((a,b)=>b.prob-a.prob).slice(0,3);
  for(const p of today.filter(p=>!top.includes(p)&&p.odds>=1.2&&p.odds<=1.6&&edge(p)>=-0.01).sort((a,b)=>b.prob-a.prob)){if(top.length>=3)break;if(!sameMatch(top,p))top.push(p)}
  for(const p of today.filter(p=>!top.includes(p)&&p.odds>=1.2&&p.odds<=1.6).sort((a,b)=>b.prob-a.prob)){if(top.length>=3)break;if(!sameMatch(top,p))top.push(p.fill?p:Object.assign({},p,{fill:true}))}
  const mix=[];for(const p of today.filter(p=>p.prob>=65&&p.odds>=1.2&&p.odds<=2.2&&edge(p)>=-0.01&&!top.some(t=>t.id==p.id)&&!sameMatch(top,p)).sort((a,b)=>safeRank(b)-safeRank(a))){if(mix.length>=6)break;if(!sameMatch(mix,p))mix.push(p)}
  const add=(l,arr,maxO)=>{for(const p of arr){if(l.length>=3)break;if(sameMatch(l,p)||l.includes(p))continue;if(maxO&&l.reduce((a,x)=>a*x.odds,1)>=maxO)break;l.push(p)}return l};
  const safeP=top.slice().sort((a,b)=>b.prob-a.prob);
  const k1=add([],safeP,1.8);
  let k2=add(add([],safeP.slice(0,1)),[...mix,...safeP.slice(1)],2.5);
  if(k1.length==k2.length&&k1.every(p=>k2.includes(p)))k2=[];
  // stor sikker kupon: de sikreste spil fra alle kampe, ingen vinduer (højst ét spil pr. hold pr. marked)
  const big=[];const key=p=>{const m=p.sel.match(/^(.*?)\s*(over|under)/i);return p.match+'|'+p.mkt+'|'+(m?m[1].trim().toLowerCase():p.sel)};
  for(const p of today.filter(p=>p.prob>=70&&p.odds>=1.15&&p.odds<=1.7).sort((a,b)=>b.prob-a.prob)){if(big.length>=8)break;if(big.some(x=>key(x)==key(p)))continue;big.push(p)}
  const rest=today.filter(p=>!top.some(t=>t.id==p.id)&&!mix.includes(p)).sort((a,b)=>b.prob-a.prob);
  const kick=today.map(p=>p.time).filter(Boolean).sort()[0]||'';
  const matches=[...new Set(today.map(p=>p.match))].map(m=>{const b=today.filter(p=>p.match==m).sort((a,c)=>c.prob-a.prob);return{match:m,league:b[0].league,time:b[0].time,bets:b}}).sort((a,b)=>(a.time||'').localeCompare(b.time||''));
  // score 1-10 (samme som forsiden)
  const safe=today.filter(p=>p.prob>=65&&p.odds>=1.2&&p.odds<=2.2&&edge(p)>=-0.01);const best=safe.slice().sort((a,b)=>b.prob-a.prob).slice(0,6);const avg=best.length?best.reduce((a,p)=>a+p.prob,0)/best.length:0;
  let sc=1+9*Math.max(0,Math.min(1,(avg-60)/30))*Math.min(1,best.length/6);sc=Math.max(1,Math.min(10,Math.round(sc)));
  const scoreLbl=sc<=3?'Svag dag':sc<=6?'Middel dag':sc<=8?'God dag':'Topdag';
  return{date,today,top,mix,k1,k2,big,rest,matches,kick,score:sc,scoreLbl,safeN:safe.length,avg};
}

// Ugens kupon: uger løber fredag-torsdag. Låses via data/weeks.json {fredag:[ids]}, ellers foreløbig.
function wkStart(s){const d=pd(s);d.setDate(d.getDate()-((d.getDay()+2)%7));return ymd(d)}
function wkEnd(s){const d=pd(s);d.setDate(d.getDate()+6);return ymd(d)}
function weekKup(all,locks){const T=ymd(new Date());const L=all.filter(p=>LEAGUES.includes(p.league));
  const starts=[...new Set(L.map(p=>wkStart(p.date)))].sort();
  let ws=starts.find(w=>wkEnd(w)>=T&&L.some(p=>wkStart(p.date)==w&&(p.status=='open'||p.date>=T)));
  if(!ws){const n=wkStart(T);const d=pd(n);if(L.some(p=>wkStart(p.date)==n))d.setDate(d.getDate()+7);return{start:ymd(d),end:wkEnd(ymd(d)),legs:[],parts:[],locked:false,days:[]}}
  const W=L.filter(p=>wkStart(p.date)==ws);let legs=[];const lock=locks&&locks[ws];
  if(lock)legs=lock.map(id=>W.find(p=>p.id==id)).filter(Boolean);
  else{const ep=p=>p.model!=null?Math.min(p.prob,p.model):p.prob;const sr=p=>ep(p)+50*Math.min(edge(p),0.05);for(const p of W.filter(p=>ep(p)>=70&&p.odds>=1.2&&p.odds<=1.6&&edge(p)>=-0.07).sort((a,b)=>sr(b)-sr(a))){if(legs.length>=6)break;if(!sameMatch(legs,p))legs.push(p)}}
  legs.sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
  const h=Math.ceil(legs.length/2);
  return{start:ws,end:wkEnd(ws),legs,parts:legs.length>=4?[legs.slice(0,h),legs.slice(h)]:[legs],fair:legs.every(p=>edge(p)>=-0.01),locked:!!lock,days:[...new Set(W.map(p=>p.date))].sort()}}
function kStatus(l){if(!l.length)return'';if(l.some(p=>p.status=='lost'))return'lost';if(l.every(p=>p.status=='won'||p.status=='void'))return'won';return'open'}
function kOdds(l){return l.reduce((a,p)=>a*p.odds,1)}
function kProb(l){return l.reduce((a,p)=>a*p.prob/100,1)}
function record(list){const s=list.filter(settled);const w=s.filter(p=>p.status=='won').length;const u=s.reduce((a,p)=>a+(p.status=='won'?p.odds-1:-1),0);return{n:s.length,w,u,pct:s.length?Math.round(100*w/s.length):0}}
async function load(){
  const base=location.pathname.includes('/designs/')?'../':'';
  const [all,cards,locks]=await Promise.all(['picks','cards','weeks'].map(f=>fetch(base+'data/'+f+'.json?v='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():(f=='weeks'?{}:[])).catch(()=>f=='weeks'?{}:[])));
  const dates=[...new Set(all.filter(p=>LEAGUES.includes(p.league)).map(p=>p.date))].sort();
  const T=ymd(new Date()),tomorrow=ymd(new Date(Date.now()+864e5));
  const q=new URLSearchParams(location.search).get('d');
  let date=q&&dates.includes(q)?q:(dates.includes(T)&&all.some(p=>p.date==T&&p.status=='open'))?T:dates.includes(tomorrow)?tomorrow:dates.filter(d=>d<=tomorrow).pop();
  const days=dates.map(d=>compute(all,d));
  const cur=days.find(d=>d.date==date)||compute(all,date);
  const past=days.filter(d=>d.date<date||d.today.every(settled));
  const hist=days.filter(d=>d.today.some(settled)).map(d=>({date:d.date,safe:record(d.top),mix:record(d.mix),tryg:kStatus(d.k1),big:kStatus(d.big),bigOdds:kOdds(d.big),trygOdds:kOdds(d.k1)}));
  const safeAll=record(days.flatMap(d=>d.top));const mixAll=record(days.flatMap(d=>d.mix));
  const trygDays=hist.filter(h=>h.tryg=='won'||h.tryg=='lost');const trygW=trygDays.filter(h=>h.tryg=='won').length;
  const botRec={};for(const p of all.filter(settled)){const b=p.bot||'chef';(botRec[b]=botRec[b]||[]).push(p)}
  const bots=Object.entries(BOTS).map(([id,b])=>{const r=record(botRec[id]||[]);const ex=(botRec[id]||[]).reduce((a,p)=>a+p.prob/100,0);return{id,name:b[0],e:b[1],c:b[2],...r,exp:r.n?Math.round(100*ex/r.n):0,todayN:cur.today.filter(p=>p.bot==id).length}}).filter(b=>b.n||b.todayN);
  const yellow=cards.filter(c=>c.date==date).sort((a,b)=>b.prob-a.prob).slice(0,10);
  const week=weekKup(all,locks);
  return{...cur,week,dates,days,hist,safeAll,mixAll,trygW,trygN:trygDays.length,bots,yellow,all};
}
function betText(l){return l.map((p,i)=>`${i+1}. ${p.match}: ${b365(p)} @ ${dk(p.odds)}`).join('\n')}
function copy(l,btn){const t=betText(l);(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{if(btn){const o=btn.textContent;btn.textContent='Kopieret ✓';setTimeout(()=>btn.textContent=o,1600)}}).catch(()=>prompt('Kopiér kuponen:',t))}
const RES={won:'✓ Vundet',lost:'✗ Tabt',void:'Annulleret',open:''};
window.KK={load,esc,dk,edge,bot,b365,dayName,shortDay,kStatus,kOdds,kProb,record,copy,betText,RES,
  pct:p=>Math.round(p.prob)+' %',val:p=>{const e=edge(p);return(e>=0?'+':'')+dk(e*100,1)+' %'},
  fair:p=>dk(100/p.prob),
  rg:'18+ · Spil ansvarligt. Vi giver statistik, ikke garantier. Brug for hjælp: StopSpillet 70 22 28 25 (gratis og anonymt) · <a href="https://www.spillemyndigheden.dk/rofus">ROFUS</a>'};
})();
