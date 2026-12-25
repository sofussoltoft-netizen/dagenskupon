// bet365 NBA-hjælpere (22/12). Ligger i bet365-fanens localStorage (kkN, kkNS, kkNGc). Mangler de, så sæt dem igen:
//   localStorage.kkN = `<nbaParse nedenfor>`; localStorage.kkNS = `<nbaStore nedenfor>`; localStorage.kkNGc = `<nbaGames nedenfor>`
// Spillerspil: åbn NBA-siden (#/AC/B18/C20604387/D48/E1453/F10/), klik fanen (Point, Rebounds, Assists, 3-point scoret,
//   "Point, assists & rebounds", Steals, Blocks, "Point & assists", "Point & rebounds"), vent 4 s, og kør
//   eval(localStorage.kkNS); nbaStore('point')   -> localStorage['kkNR_point'] (kamp#kamp; kamp = titel~tid~række;række)
//   Læs i bidder på 980 tegn og gem som /tmp/nba_work/b365/<point|rebounds|assists|threes|pra|steals|blocks|pa|pr|ra>.txt (ra = assists & rebounds)
// Kamplinjer: på Matchkupon-fanen: eval(localStorage.kkNGc); nbaGames() -> localStorage.kkNG -> /tmp/nba_work/gamelines.txt
// "Denne side er desværre ikke længere tilgængelig" = markedet er ikke åbent endnu (reload hjælper ikke). Sig det, spring ikke over i stilhed.
// Kampsiderne (fundet 22/12 kl. 18): når NBA-sidens fane er lukket, så klik på holdnavnet på NBA-siden. Kampens egen side har fanen
//   Popular (I0) med 6 tabeller á 6 spillere: Point, 3-point scoret, Rebounds, Assists, "Point, assists & rebounds" og Steals.
//   eval(localStorage.kkNMc); await nbaMP('tor')  -> localStorage['kkNM_tor'] (sektion~række;række#sektion~...). Nøglen er udeholdets
//   forkortelse med små bogstaver (tor for TOR Raptors @ WAS Wizards). Gem som /tmp/nba_work/mp/<nøgle>.txt og kør
//   python3 -I tools/nba/mp_to_b365.py /tmp/nba_work/mp /tmp/nba_work/b365 /tmp/nba_work/gamelines.txt
//   Kampsidens andre faner gav "ikke tilgængelig", og Blocks, P&A, P&R, A&R, S&B og alternative linjer kunne ikke foldes ud (lukket).
//   Sproget skifter mellem dansk og engelsk (Points / Threes Made ...); nbaMP og mp_to_b365.py kender begge.
//   Kommer man tilbage fra en lukket side, er fanebjælken væk: location.hash='#/AC/B18/C20604387/D48/E1453/F10/'; location.reload().

// --- kkN ---
window.nbaParse=function(){
const lt=e=>[...e.querySelectorAll('*')].filter(x=>x.children.length==0&&x.textContent.trim()).map(x=>x.textContent.trim());
const games=[];
const labs=[...document.querySelectorAll('*')].filter(e=>e.children.length==0&&e.textContent.trim()=='Spiller / Last 5');
for(const lab of labs){
 let t=lab;while(t&&!(t.children.length>=2&&/\d\.\d/.test(t.textContent)))t=t.parentElement;if(!t)continue;
 const pcol=[...t.children].find(c=>c.textContent.includes('Spiller / Last 5'));
 let rowsC=null;for(const e of pcol.querySelectorAll('*')){const k=[...e.children];if(k.length>=2&&k.every(r=>/[A-Za-zÀ-ž]{2,}/.test(r.textContent))&&!e.textContent.includes('Spiller / Last')){rowsC=e;break}}
 if(!rowsC)continue;
 const rows=[...rowsC.children].map(r=>{const x=lt(r);const nm=x.find(s=>/[A-Za-zÀ-ž]{2,}/.test(s));const nums=x.filter(s=>/^\d+$/.test(s));return{name:nm,l5:nums.slice(-5).join('.')}});
 const cols=[];for(const e of t.querySelectorAll('*')){const k=[...e.children];if(k.length==2&&/^\d+$/.test(k[0].textContent.trim())&&k[1].children.length==rows.length)cols.push({k:+k[0].textContent.trim(),c:[...k[1].children].map(c=>{const s=c.textContent.trim();return/^\d+\.\d+$/.test(s)?s:''})})}
 let g=t,title='',time='';for(let i=0;i<8&&g;i++){g=g.parentElement;const x=g?lt(g):[];const ti=x.find(s=>/ @ /.test(s));if(ti){title=ti;time=x.find(s=>/\d\d:\d\d/.test(s))||'';break}}
 games.push({title,time,rows:rows.map((r,i)=>r.name+'|'+r.l5+'|'+cols.map(c=>c.c[i]?c.k+':'+c.c[i]:'').filter(Boolean).join(','))});
}
return games};

// --- kkNS ---
window.nbaStore=function(mk){eval(localStorage.kkN);const g=nbaParse();const s=g.map(x=>x.title+'~'+x.time+'~'+x.rows.map(r=>{const[nm,l5,ls]=r.split('|');const f=(ls||'').split(',').filter(z=>{const o=+z.split(':')[1];return o>=1.05&&o<=3.0}).join(',');return f?nm+'|'+l5+'|'+f:''}).filter(Boolean).join(';')).join('#');localStorage['kkNR_'+mk]=s;return mk+': '+g.length+' kampe, '+s.length+' tegn'}

// --- kkNGc ---
window.nbaGames=function(){const L=document.body.innerText.split('\n').map(s=>s.trim()).filter(Boolean);const out=[];let day='';
for(let i=0;i<L.length;i++){if(/^(Man|Tir|Ons|Tor|Fre|Lør|Søn) \d+ \w+$/.test(L[i])){day=L[i];continue}
 if(/^[A-Z]{2,4} \S/.test(L[i])&&/^[A-Z]{2,4} \S/.test(L[i+1]||'')&&/^[+-][\d.]+$/.test(L[i+2]||'')){const a=L[i],h=L[i+1],s=L.slice(i+2,i+14);
  const t=s.find(x=>/^\d\d:\d\d$/.test(x))||'';out.push([day,t,a,h,s[0]+':'+s[1],s[2]+':'+s[3],s[4]+':'+s[5],s[6]+':'+s[7],s[8],s[9]].join('|'));i+=11}}
localStorage.kkNG=out.join('#');return out.length+' kampe, '+localStorage.kkNG.length+' tegn'};

// --- kkNMc (kampsiderne, se øverst) ---
window.nbaMP=async function(key){
const LB=/^(Spiller|Player) \/ Last 5$/,LB2=/(Spiller|Player) \/ Last/;
const clk=e=>{for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window}))};
const leaves=()=>[...document.querySelectorAll('*')].filter(e=>e.children.length==0&&e.textContent.trim());
for(const v of leaves().filter(e=>/^(Vis flere|Show more)$/.test(e.textContent.trim())))clk(v);
await new Promise(r=>setTimeout(r,1500));
const lt=e=>[...e.querySelectorAll('*')].filter(x=>x.children.length==0&&x.textContent.trim()).map(x=>x.textContent.trim());
const out=[];
for(const lab of leaves().filter(e=>LB.test(e.textContent.trim()))){
 let t=lab;while(t&&!(t.children.length>=2&&/\d\.\d/.test(t.textContent)))t=t.parentElement;if(!t)continue;
 const pcol=[...t.children].find(c=>LB2.test(c.textContent));
 let rowsC=null;for(const e of pcol.querySelectorAll('*')){const k=[...e.children];if(k.length>=2&&k.every(r=>/[A-Za-zÀ-ž]{2,}/.test(r.textContent))&&!LB2.test(e.textContent)){rowsC=e;break}}
 if(!rowsC)continue;
 const rows=[...rowsC.children].map(r=>{const x=lt(r);const nm=x.find(s=>/[A-Za-zÀ-ž]{2,}/.test(s));const nums=x.filter(s=>/^\d+$/.test(s));return{name:nm,l5:nums.slice(-5).join('.')}});
 const cols=[];for(const e of t.querySelectorAll('*')){const k=[...e.children];if(k.length==2&&/^\d+$/.test(k[0].textContent.trim())&&k[1].children.length==rows.length)cols.push({k:+k[0].textContent.trim(),c:[...k[1].children].map(c=>{const s=c.textContent.trim();return/^\d+\.\d+$/.test(s)?s:''})})}
 let g=t,sec='';for(let i=0;i<10&&g;i++){g=g.parentElement;if(!g)break;const x=lt(g);const j=x.findIndex(s=>LB.test(s));if(j>0){const c=x.slice(0,j).filter(s=>s!='BV'&&s!='BB');if(c.length){sec=c[c.length-1];break}}}
 out.push(sec+'~'+rows.map((r,i)=>{const f=cols.map(c=>c.c[i]?c.k+':'+c.c[i]:'').filter(z=>z&&+z.split(':')[1]>=1.05&&+z.split(':')[1]<=3.0).join(',');return f?r.name+'|'+r.l5+'|'+f:''}).filter(Boolean).join(';'));
}
localStorage['kkNM_'+key]=out.join('#');return key+': '+out.length+' tabeller ('+out.map(s=>s.split('~')[0]+'/'+(s.split('~')[1]||'').split(';').filter(Boolean).length).join(', ')+'), '+localStorage['kkNM_'+key].length+' tegn'}

// nbaAlt (23/12): alternative handicap-/totallinjer på konkurrencesiden (.../D47/E181285/F47/N0/ handicap, .../D47/E181286/F47/N0/ total).
// Gem som localStorage.kkALT og kør eval(localStorage.kkALT); nbaAlt(). Giver "titel~tid~Etiket|linje:odds,...~Etiket|linje:odds,..." pr. kamp, adskilt af '#'.
nbaAlt=()=>{const L=document.body.innerText.split('\n').map(s=>s.trim()).filter(Boolean);const num=s=>/^[+-]?\d+(\.\d+)?$/.test(s);const out=[];for(let i=0;i<L.length;i++){if(/ @ /.test(L[i])&&/^\S+ \d+ \S+ \d\d:\d\d$/.test(L[i+1]||'')){const g={t:L[i],w:L[i+1],s:[]};let j=i+2;while(j<L.length&&!(/ @ /.test(L[j])&&/^\S+ \d+ \S+ \d\d:\d\d$/.test(L[j+1]||''))){if(num(L[j])&&num(L[j+1]||'')&&g.s.length){g.s[g.s.length-1][1].push(L[j]+':'+L[j+1]);j+=2;continue}if(!num(L[j]))g.s.push([L[j],[]]);j++}out.push(g.t+'~'+g.w+'~'+g.s.filter(x=>x[1].length).map(x=>x[0]+'|'+x[1].join(',')).join('~'));i=j-1}}return out.join('#')}

// kkdiff (23/12): ved genlæsning af en fane. Gem først localStorage['kkOLD_'+f]=localStorage['kkNR_'+f], kør nbaStore(f), og så kkdiff(gammel, ny).
// Giver linjer: G<i> (gammel kampoverskrift nr. i), H<overskrift> (ny), o<kamp>.<a>[-<b>] (uændrede rækker), n<række> (ny række).
// Byg filen igen med python3 -I /tmp/nba_scripts/rowpatch.py <gammel fil> <ny fil> (scriptet ligger også i tools/nba/rowpatch.py).
kkdiff=(o,n)=>{const P=s=>s.split('#').filter(Boolean).map(g=>{const i=g.indexOf('~'),j=g.indexOf('~',i+1);return {h:g.slice(0,j),r:g.slice(j+1).split(';').filter(Boolean)}});const O=P(o),N=P(n);const idx={},gidx={};O.forEach((g,gi)=>{gidx[g.h]=gi;g.r.forEach((r,ri)=>idx[r]=[gi,ri])});const out=[];N.forEach(g=>{out.push(gidx[g.h]!==undefined?'G'+gidx[g.h]:'H'+g.h);let run=null;const fl=()=>{if(run){out.push('o'+run[0]+'.'+run[1]+(run[2]>run[1]?'-'+run[2]:''));run=null}};g.r.forEach(r=>{const k=idx[r];if(k){if(run&&run[0]==k[0]&&run[2]+1==k[1])run[2]=k[1];else{fl();run=[k[0],k[1],k[1]]}}else{fl();out.push('n'+r)}});fl()});return out.join('\n')}

// nbaAltTot (25/12): nbaAlt læser alternativ total forkert på den nye side, hvor hver kamp har blokke af
// [linjer..., "Over", odds..., "Under", odds...]. Brug nbaAltTot() på .../D47/E181286/F47/N0/ i stedet.
// Giver "titel~tid~Over|linje:odds,...~Under|linje:odds,..." pr. kamp, adskilt af '#' (samme format som nbaAlt).
nbaAltTot=()=>{const L=document.body.innerText.split('\n').map(s=>s.trim()).filter(Boolean);const num=s=>/^[+-]?\d+(\.\d+)?$/.test(s);const isH=i=>/ @ /.test(L[i])&&/^\S+ \d+ \S+ \d\d:\d\d$/.test(L[i+1]||'');const out=[];for(let i=0;i<L.length;i++){if(!isH(i))continue;const ov=[],un=[];let lines=[],mode=null,k=0,j=i+2;for(;j<L.length&&!isH(j);j++){const s=L[j];if(s=='Over'){mode='o';k=0;continue}if(s=='Under'){mode='u';k=0;continue}if(!num(s))continue;if(mode=='u'&&k>=lines.length){mode=null;lines=[]}if(mode===null){lines.push(s);continue}if(k<lines.length)(mode=='o'?ov:un).push(lines[k]+':'+s);k++}if(ov.length||un.length)out.push(L[i]+'~'+L[i+1]+'~Over|'+ov.join(',')+'~Under|'+un.join(','));i=j-1}return out.join('#')}
