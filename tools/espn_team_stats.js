// Holdstatistik fra ESPN til tools/offtk_brake.py (26/12). Køres i en espn.com-fane i Chrome (fetch til site.api.espn.com).
// 1) eval filen, så: window._t='run';kkTeamStats(['eng.1','eng.2'],[2026],'2026-12-20').then(x=>window._t=x);  -> poll window._t
//    (henter kun færdige kampe fra og med datoen; 5 ad gangen; ca. 2 min for 2.300 kampe)
// 2) window._t='run';kkTeamExport().then(x=>window._t=x);  -> body = <article> med 'TSSTART'+gzip-base64+'TSEND' (fyldt op til 60.000 tegn)
//    Læs med to get_page_text (max_chars 70000) i ét browser_batch, pak ud i containeren og tilføj linjerne til
//    /mnt/project-files/football/cards/espn_teamstats_eng12_2024_26.txt (offtk_brake.py fjerner dubletter efter kamp-id).
// Linje: id|dato|liga|hjemme|offside|tacklinger|hjørnespark|skud på mål|frispark begået|gule|vundne tacklinger|ude|... (samme 7 tal)
window.kkTeamStats=async(leagues,years,since)=>{const B='https://site.api.espn.com/apis/site/v2/sports/soccer/';const ev=[];
 for(const lg of leagues)for(const y of years){const j=await (await fetch(B+lg+'/scoreboard?dates='+y+'&limit=1000')).json();
  for(const e of j.events||[]){if(e.date<(since||'2024-08-01')||!e.status?.type?.completed)continue;ev.push([lg,e.id,e.date])}}
 const seen=new Set();const E=ev.filter(e=>!seen.has(e[1])&&seen.add(e[1]));window._TS={};let done=0,err=0;
 const one=async([lg,id,date])=>{const d=await (await fetch(B+lg+'/summary?event='+id)).json();const R={};
  for(const t of d.boxscore?.teams||[]){const s={};for(const x of t.statistics||[])s[x.name]=x.displayValue;
   R[t.homeAway]=[t.team?.displayName,+s.offsides||0,+s.totalTackles||0,+s.wonCorners||0,+s.shotsOnTarget||0,+s.foulsCommitted||0,+s.yellowCards||0,+s.effectiveTackles||0]}
  if(R.home&&R.away){window._TS[id]=[date.slice(0,10),lg,...R.home,...R.away];done++}};
 const q=E.slice();const work=async()=>{while(q.length){const e=q.shift();try{await one(e)}catch(x){err++}}};
 await Promise.all([work(),work(),work(),work(),work()]);return 'done '+E.length+' new '+done+' err '+err};
window.kkTeamExport=async()=>{const s=Object.entries(window._TS||{}).map(([k,v])=>k+'|'+v.join('|')).join('\n');
 const cs=new Blob([s]).stream().pipeThrough(new CompressionStream('gzip'));const buf=new Uint8Array(await new Response(cs).arrayBuffer());
 let b='';for(let i=0;i<buf.length;i+=32768)b+=String.fromCharCode.apply(null,buf.subarray(i,i+32768));const c=btoa(b);
 document.body.innerHTML='';const a=document.createElement('article');a.textContent='TSSTART'+c+'TSEND'+'#'.repeat(Math.max(0,60000-c.length));
 document.body.appendChild(a);return 'b64 '+c.length+' rows '+Object.keys(window._TS||{}).length};
