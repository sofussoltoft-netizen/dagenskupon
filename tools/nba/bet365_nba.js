// bet365 NBA-hjælpere (22/12). Ligger i bet365-fanens localStorage (kkN, kkNS, kkNGc). Mangler de, så sæt dem igen:
//   localStorage.kkN = `<nbaParse nedenfor>`; localStorage.kkNS = `<nbaStore nedenfor>`; localStorage.kkNGc = `<nbaGames nedenfor>`
// Spillerspil: åbn NBA-siden (#/AC/B18/C20604387/D48/E1453/F10/), klik fanen (Point, Rebounds, Assists, 3-point scoret,
//   "Point, assists & rebounds", Steals, Blocks, "Point & assists", "Point & rebounds"), vent 4 s, og kør
//   eval(localStorage.kkNS); nbaStore('point')   -> localStorage['kkNR_point'] (kamp#kamp; kamp = titel~tid~række;række)
//   Læs i bidder på 980 tegn og gem som /tmp/nba_work/b365/<point|rebounds|assists|threes|pra|steals|blocks|pa|pr>.txt
// Kamplinjer: på Matchkupon-fanen: eval(localStorage.kkNGc); nbaGames() -> localStorage.kkNG -> /tmp/nba_work/gamelines.txt
// "Denne side er desværre ikke længere tilgængelig" = markedet er ikke åbent endnu (reload hjælper ikke). Sig det, spring ikke over i stilhed.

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
