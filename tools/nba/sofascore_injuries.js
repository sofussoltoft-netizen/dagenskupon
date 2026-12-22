// Kør i en Sofascore-fane med javascript_tool. Gemmer skader for NBA-kampe de næste 36 timer i localStorage.kkInj
// som "Navn|status|Hold;..." (status out/doubtful). Læs bagefter i bidder: localStorage.kkInj.slice(0,980) osv.
// Gem i /tmp/nba_work/injuries.txt med én spiller pr. linje (tr ';' '\n').
const j=u=>fetch('/api/v1'+u).then(r=>r.ok?r.json():{}); const now=Date.now()/1000; let ev=[];
for(let p=0;p<3;p++){const r=await j('/unique-tournament/132/season/100772/events/next/'+p); if(!r.events)break; ev=ev.concat(r.events); if(!r.hasNextPage)break}
ev=ev.filter(e=>e.startTimestamp<now+36*3600); const out=[];
for(const e of ev){const lu=await j('/event/'+e.id+'/lineups'); for(const s of ['away','home']){const tn=(s=='away'?e.awayTeam:e.homeTeam).shortName;
  for(const m of ((lu[s]||{}).missingPlayers||[]))out.push(m.player.name+'|'+(m.type=='missing'?'out':m.type)+'|'+tn)}}
localStorage.kkInj=out.join(';'); ev.length+' kampe, '+out.length+' skader, '+localStorage.kkInj.length+' tegn'
