// Kør i en Sofascore-fane med javascript_tool, med window.KQ sat først (settle.py --query skriver den linje):
// KQ = [[usDato, 'Ude', 'Hjemme', ['Spiller', ...]], ...]. Gemmer i localStorage.kkBox:
//   kamp:    "G|usDato|Ude|Hjemme|status|udeScore|hjemmeScore"
//   spiller: "P|usDato|Ude|Hjemme|Navn|sekunder|point|rebounds|assists|trepoint|steals|blocks" (sekunder 0 = spillede ikke)
// Læs i bidder (slice(0,980) osv.), gem som /tmp/nba_work/box.txt (tr ';' '\n'), og kør settle.py.
const j=u=>fetch('/api/v1'+u).then(r=>r.ok?r.json():{});
const nm=s=>s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/-/g,' ').replace(/[^a-z ]/g,'').split(' ').filter(w=>w&&!['jr','sr','ii','iii','iv'].includes(w)).join(' ');
let ev=[]; for(let p=0;p<2;p++){const r=await j('/unique-tournament/132/season/100772/events/last/'+p); if(r.events)ev=ev.concat(r.events)}
const usd=e=>new Date(e.startTimestamp*1000-6*3600e3).toISOString().slice(0,10); const out=[];
for(const [d,a,h,names] of window.KQ){const e=ev.find(e=>usd(e)==d&&e.awayTeam.shortName==a&&e.homeTeam.shortName==h); if(!e){out.push(['G',d,a,h,'ukendt',0,0].join('|'));continue}
  out.push(['G',d,a,h,e.status.type,(e.awayScore||{}).current??'',(e.homeScore||{}).current??''].join('|'));
  if(e.status.type!='finished'||!names.length)continue;
  const lu=await j('/event/'+e.id+'/lineups'); const pl=[...((lu.away||{}).players||[]),...((lu.home||{}).players||[])];
  for(const n of names){const k=nm(n); let x=pl.find(p=>nm(p.player.name)==k);
    if(!x){const w=k.split(' '); x=pl.find(p=>{const q=nm(p.player.name).split(' ');return q[q.length-1]==w[w.length-1]&&q[0][0]==w[0][0]})}
    const s=(x&&x.statistics)||{}; out.push(['P',d,a,h,n,s.secondsPlayed||0,s.points||0,s.rebounds||0,s.assists||0,s.threePointsMade||0,s.steals||0,s.blocks||0].join('|'))}}
localStorage.kkBox=out.join(';'); out.length+' linjer, '+localStorage.kkBox.length+' tegn'
