/* Kupon Klubben – kampsider (Frederik 24/12 12:51: "folk også gerne vil have kuponer på specifikke kampe og Odds på specifikke kampe";
   13:00 valgte han "Ja, byg den direkte på siden"). Bruges af kamp.html og listen "Kampene i dag" på forsiden. Kræver core.js (KK).
   Kamp-kupon = 2-5 spil fra SAMME kamp, som man bygger under "Byg væddemål" hos bet365. */
(function(){
const {esc,dk}=KK;
const NBA=KK.SPORT=='nba';
// bet365 Byg væddemål, NBA (tjekket 24/12 00:30): kun Point, Assists, Rebounds, 3'ere pr. spiller plus kamp- og holdspil. Ingen kombi-spil.
const NBA_BB=new Set(['point','rebound','assist','trepoint','vinder','handicap','total']);
const MK={hjorne:'Hjørnespark',resultat:'Resultat',mal:'Mål',skud:'Skud',kort:'Kort',tackle:'Tacklinger',offside:'Offside',longshot:'Lange odds',chef:'Chef-Bent',
  point:'Point',rebound:'Rebounds',assist:'Assists',trepoint:'3-pointere',combo:'Kombi (P+R+A)',forsvar:'Steals og blocks',handicap:'Handicap',total:'Kamptotal',vinder:'Kampvinder'};
const ORDER=NBA?['vinder','handicap','total','point','rebound','assist','trepoint','combo','forsvar']:['resultat','mal','hjorne','kort','skud','tackle','offside','longshot','chef'];

// samme modstrids-regler som core.js (against): resultat/handicap skal holde med samme hold, over og under i samme marked må ikke blandes
const fam=p=>p.mkt.replace(/^Alternativ[t]? /i,'').toLowerCase();
const SIDE=/^(resultat|kampresultat|dobbeltchance|vinder|handicap)/;
const side=s=>/ eller .+ vinder$/i.test(s)?'*':s.replace(/\s+(vinder|eller uafgjort|[+-]\d+(?:[.,]\d+)?)$/i,'').trim().toLowerCase();
const dir=p=>/\bunder\b|: nej$/i.test(p.sel)?'u':/\bover\b|\d\+|: ja$/i.test(p.sel)?'o':'';
const subj=p=>{const m=p.sel.match(/^(.*?)\s*(over|under|\d+\+)/i);const w=m?m[1].trim().toLowerCase():'';return !w||/^begge hold/.test(w)?'':w};
const against=(a,b)=>a.match==b.match&&(SIDE.test(fam(a))&&SIDE.test(fam(b))?(side(a.sel)!=side(b.sel)||side(a.sel)=='*'):fam(a)==fam(b)&&dir(a)&&dir(b)&&dir(a)!=dir(b)&&(subj(a)==''||subj(b)==''||subj(a)==subj(b)));
const key=p=>{const m=p.sel.match(/^(.*?)\s*(over|under|\d+\+)/i);return p.match+'|'+fam(p)+'|'+(m?m[1].trim().toLowerCase():p.sel)};

// kan spillet bygges i bet365's Byg væddemål?
const bbWhy=p=>{if(p.status=='void')return'Annulleret';if(/^Starter ikke/.test(p.warn||''))return'Spilleren starter ikke';
  if(NBA&&(!NBA_BB.has(p.bot)||/^Alternativ/i.test(p.mkt)))return'Findes ikke i Byg væddemål';if(!NBA&&p.bot=='offside')return'Findes ikke i Byg væddemål';return''};
const bb=p=>!bbWhy(p);
// kan p komme på kuponen l? Ikke to spil på samme ting, ikke spil der går imod hinanden, ét resultatspil, én ting pr. spiller/hold
function clash(l,p){
  for(const x of l){
    if(x.id==p.id)return x;
    if(key(x)==key(p)||against(x,p))return x;
    if(SIDE.test(fam(x))&&SIDE.test(fam(p)))return x;
    const a=subj(x),b=subj(p);if(a&&a==b)return x;
  }
  // spil fra samme marked hænger tæt sammen (tre kort-under-spil er næsten ét spil), og bet365 sætter prisen ned for dem i Byg væddemål.
  // Fodbold: højst ét spil pr. bot (marked). NBA: højst to pr. bot, og aldrig to på samme spiller (ovenfor).
  const same=l.filter(x=>(x.bot||'chef')==(p.bot||'chef'));if(same.length>=(NBA?2:1))return same[0];
  return null}

// bedste kombination: flest procent ganget sammen inden for odds-rammen (ved lige: højeste odds)
function best(c,min,max,lo,hi){
  let b=null;const l=[];
  const rec=(i,o,ch)=>{
    if(l.length>=min&&o>=lo-1e-9&&o<=hi+1e-9&&(!b||ch>b.ch+1e-9||(Math.abs(ch-b.ch)<=1e-9&&o>b.o)))b={l:l.slice(),o,ch};
    if(l.length>=max||o>hi||(b&&ch<=b.ch))return;
    for(let j=i;j<c.length;j++){const p=c[j];if(clash(l,p))continue;l.push(p);rec(j+1,o*p.odds,ch*p.prob/100);l.pop()}};
  rec(0,1,1);return b?b.l:[]}
// To forslag pr. kamp:
//  Sikker: 2-3 spil, hvert mindst 72 %, samlet ca. 1,50-2,10
//  Modig:  3-5 spil, hvert mindst 60 %, samlet ca. 2,50-4,50
function kupons(m){
  const c=m.bets.filter(p=>bb(p)&&p.bot!='longshot'&&!p.value&&p.odds>=1.1).sort((a,b)=>b.prob-a.prob);
  const safe=best(c.filter(p=>p.prob>=72&&p.odds<=1.6).slice(0,30),2,3,1.5,2.1);
  const bold=best(c.filter(p=>p.prob>=60&&p.odds<=2.2).slice(0,28),3,5,2.5,4.5);
  return{safe,bold}}

// grupper kampens spil efter marked (bot)
function groups(m){const g={};for(const p of m.bets)(g[p.bot||'chef']=g[p.bot||'chef']||[]).push(p);
  return Object.entries(g).sort((a,b)=>(ORDER.indexOf(a[0])+99)%99-(ORDER.indexOf(b[0])+99)%99).map(([id,l])=>({id,name:MK[id]||id,bot:KK.bot({bot:id}),bets:l.sort((a,b)=>b.prob-a.prob)}))}

const teams=m=>m.match.split(/\s+[–@-]\s+/);
const ko=m=>KK.tm(m.bets[0]||{});
const res=p=>p.status=='won'?'<span class="ok">✓</span>':p.status=='lost'?'<span class="no">✗</span>':'';
const av=b=>`<i class="av" style="--c:${b.c=='#ffffff'?'#b9d6c5':b.c}" aria-hidden="true">${b.e}</i>`;
const why=p=>`<details class="why"><summary>Hvorfor?</summary><p>${esc(p.why)}</p><dl><dt>Chance</dt><dd>${KK.pct(p)}</dd><dt>Fair odds</dt><dd>${KK.fair(p)}</dd><dt>bet365</dt><dd>${dk(p.odds)}</dd><dt>Bot</dt><dd>${KK.bot(p).e} ${KK.bot(p).name}</dd>${bb(p)?'':`<dt>Byg væddemål</dt><dd>${bbWhy(p)}</dd>`}</dl></details>`;
const HOW=NBA?'Åbn kampen hos bet365, vælg fanen Byg væddemål (Spiller - Milepæle) og find spillene.':'Åbn kampen hos bet365, vælg fanen Byg væddemål og find spillene.';
// kuponens bund: odds, chance og kopiér
function kTot(l,id){if(!l.length)return'';const o=KK.kOdds(l),s=KK.kStatus(l);
  return `<div class="ktot"><div><b>ca. ${dk(o)}</b><small>ca. ${Math.round(KK.kProb(l)*100)} % chance · 10 kr giver ca. ${dk(10*o,0)} kr</small>${s=='won'?'<div class="st won">✓ Kuponen gik hjem</div>':s=='lost'?'<div class="st lost">✗ Kuponen tabte</div>':''}</div><button class="cp" data-cp="${id}">Kopiér</button></div>
  <p class="kn">${HOW} bet365 regner selv den samlede odds. Den bliver tit lidt lavere end vores, fordi spil fra samme kamp hænger sammen. Chancen er derfor også et skøn.</p>`}
function kLegs(l){return l.map(p=>`<div class="kl"><span>${esc(p.sel)}<small>${KK.b365(p)!=p.sel?`Hos bet365: ${esc(KK.b365(p))} · `:''}${KK.bot(p).e} ${KK.bot(p).name} · ${KK.pct(p)}</small></span><b>${dk(p.odds)} ${res(p)}</b></div>`).join('')}
// kort til kamplisten (forsiden og kampsiden)
const card=(m,href)=>{const k=kupons(m);const l=k.safe.length?k.safe:k.bold;const s=l.length?KK.kStatus(l):'';
  return`<a class="card km" href="${esc(href)}"><small>${esc(m.league)} · ${esc(ko(m))}</small><b>${esc(m.match)}</b><small>${m.bets.length} spil${l.length?` · kamp-kupon ca. ${dk(KK.kOdds(l))}${s=='won'?' ✓':s=='lost'?' ✗':''}`:''}</small><i aria-hidden="true"></i></a>`};
// registrér kuponer til Kopiér-knapper
const REG={};let rid=0;const reg=l=>{const id='k'+(++rid);REG[id]=l;return id};
document.addEventListener('click',e=>{const b=e.target.closest('[data-cp]');if(b&&REG[b.dataset.cp])KK.copy(REG[b.dataset.cp],b)});


window.KAMP={card,NBA,MK,bb,bbWhy,clash,kupons,groups,teams,ko,res,av,why,kTot,kLegs,reg,HOW};
})();
