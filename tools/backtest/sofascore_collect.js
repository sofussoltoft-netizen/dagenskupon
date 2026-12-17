(async()=>{
const A='/api/v1';
const j=async u=>{for(let t=0;t<3;t++){try{const r=await fetch(A+u);if(r.status===404)return null;if(r.ok)return await r.json();}catch(e){}await new Promise(r=>setTimeout(r,1500*(t+1)));}return null;};
const db=await new Promise((res,rej)=>{const q=indexedDB.open('kk_bt',1);q.onupgradeneeded=()=>{q.result.createObjectStore('m');q.result.createObjectStore('meta')};q.onsuccess=()=>res(q.result);q.onerror=rej;});
const put=(st,k,v)=>new Promise(r=>{const tx=db.transaction(st,'readwrite');tx.objectStore(st).put(v,k);tx.oncomplete=r;});
const keys=st=>new Promise(r=>{const q=db.transaction(st).objectStore(st).getAllKeys();q.onsuccess=()=>r(q.result);});
window.__KK={db,put,keys};
const have=new Set(await keys('m'));
const S=window.__S3={running:true,done:have.size,err:0,cur:'',list:[]};
const UTS=[17,8,23,35,34];
for(const ut of UTS){const ss=await j(`/unique-tournament/${ut}/seasons`);if(!ss)continue;for(const s of ss.seasons.slice(0,3))S.list.push([ut,s.id]);}
for(const [ut,s] of S.list){
  for(let r=1;r<=38;r++){
    S.cur=ut+':'+s+':'+r;
    const ev=await j(`/unique-tournament/${ut}/season/${s}/events/round/${r}`);
    if(!ev||!ev.events||!ev.events.length)break;
    const fin=ev.events.filter(e=>e.status&&e.status.type==='finished'&&!have.has(e.id));
    for(let i=0;i<fin.length;i+=2){
      await Promise.all(fin.slice(i,i+2).map(async e=>{
        const [lu,inc]=await Promise.all([j(`/event/${e.id}/lineups`),j(`/event/${e.id}/incidents`)]);
        if(!lu||!lu.home||!lu.home.players){S.err++;return;}
        const cards={};for(const x of (inc&&inc.incidents)||[]){if(x.incidentType==='card'&&x.player){const c=cards[x.player.id]=cards[x.player.id]||[0,0];if(x.incidentClass==='yellow')c[0]++;else c[1]++;}}
        const rows=[];
        for(const side of ['home','away']){const tm=side==='home'?e.homeTeam.id:e.awayTeam.id,op=side==='home'?e.awayTeam.id:e.homeTeam.id;
          for(const p of lu[side].players){const st=p.statistics||{};const c=cards[p.player.id]||[0,0];
            rows.push([ut*100000+s%100000,e.id,e.startTimestamp,tm,op,side==='home'?1:0,p.player.id,p.position||p.player.position||'',p.substitute?0:1,st.minutesPlayed||0,st.onTargetScoringAttempt||0,(st.totalShots!=null?st.totalShots:((st.onTargetScoringAttempt||0)+(st.shotOffTarget||0)+(st.blockedScoringAttempt||0))),st.fouls||0,st.wasFouled||0,st.totalTackle||0,st.totalOffside||0,c[0],c[1]]);}}
        await put('m',e.id,rows);have.add(e.id);S.done++;
      }));
    }
  }
}
S.running=false;
})();
'started'
