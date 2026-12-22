/* Lyskaster-stilen (design 19) i 5 farver. Hver lysN.html sætter window.T før denne fil. */
(function(){
const T=Object.assign({acc:'#7dffb2',acc2:'#ffd60a',ink:'#fff',mute:'#b9d4c6',bg:'#030814',ground:'#0f5a32',ground2:'#06281a',glass1:'#ffffff1c',glass2:'#ffffff08',line:'#ffffff2a',beam:'#fff6',onAcc:'#04140b',font:'Sora',title:'Aftenens 3 sikreste',rank:false,snow:false,grid:false,light:false},window.T||{});
document.head.insertAdjacentHTML('beforeend',`<link href="https://fonts.googleapis.com/css2?family=${T.font.replace(/ /g,'+')}:wght@400;600;800${T.hfont?'&family='+T.hfont.replace(/ /g,'+')+':wght@600;800':''}&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box}body{margin:0;color:${T.ink};font:15px/1.5 "${T.font}",system-ui,sans-serif;min-height:100vh;background:${T.bg};overflow-x:hidden}
a{color:inherit}h1,h2,h3{margin:0}
.sky{position:fixed;inset:0;z-index:-1;background:radial-gradient(ellipse at 50% 120%,${T.ground} 0,${T.ground2} 30%,${T.bg} 65%)}
.beam{position:absolute;top:-10%;width:30vw;height:120vh;background:linear-gradient(${T.beam},transparent 70%);filter:blur(30px);transform-origin:top;opacity:.35;animation:sw 9s ease-in-out infinite alternate}
.beam.a{left:-5vw;transform:rotate(-28deg)}.beam.b{right:-5vw;transform:rotate(28deg);animation-delay:-4s}
@keyframes sw{to{opacity:.15;filter:blur(40px)}}
.stand{position:absolute;bottom:0;left:0;right:0;height:28vh;background:repeating-linear-gradient(90deg,#0004 0 3px,#0002 3px 7px);clip-path:polygon(0 40%,15% 20%,85% 20%,100% 40%,100% 100%,0 100%);opacity:.8}
.grid{position:absolute;left:-50%;right:-50%;bottom:0;height:45vh;background:linear-gradient(${T.acc}55 1px,transparent 1px) 0 0/100% 40px,linear-gradient(90deg,${T.acc}55 1px,transparent 1px) 0 0/60px 100%;transform:perspective(400px) rotateX(60deg);transform-origin:bottom;mask:linear-gradient(transparent,#000 60%)}
.snow i{position:absolute;top:-10px;width:4px;height:4px;border-radius:50%;background:#fff;opacity:.7;animation:fall linear infinite}@keyframes fall{to{transform:translateY(110vh)}}
@media(prefers-reduced-motion:reduce){.beam,.snow i{animation:none}}
.w{max-width:1100px;margin:0 auto;padding:22px 16px 40px}
.hd{display:flex;justify-content:space-between;align-items:center}.hd b{font-weight:800;font-size:20px;letter-spacing:.02em}.hd b span{color:${T.acc}}.age{font-size:12px;border:1px solid currentColor;border-radius:99px;padding:1px 8px;opacity:.8}
.days{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:14px 0}.days a{flex:none;text-decoration:none;font-size:13px;padding:6px 12px;border-radius:99px;background:${T.glass1};border:1px solid ${T.line};backdrop-filter:blur(8px)}.days a.on{background:${T.acc};color:${T.onAcc};font-weight:800;border-color:${T.acc}}
.hero{text-align:center;padding:26px 0 18px}.hero h1{font-size:clamp(32px,6vw,62px);font-weight:800;letter-spacing:-.03em;text-shadow:0 0 30px ${T.acc}55}.hero p{color:${T.mute};margin:6px 0 0}
.glass{background:linear-gradient(135deg,${T.glass1},${T.glass2});border:1px solid ${T.line};backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-radius:24px;box-shadow:0 20px 50px #0005}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;perspective:900px;align-items:start}
.c{padding:20px;transition:transform .2s;position:relative;overflow:hidden}
.c .rk{position:absolute;right:14px;top:6px;font-size:64px;font-weight:800;opacity:.12;line-height:1}
.c .lg{font-size:12px;color:${T.mute}}.c h3{font-size:19px;margin:8px 0 2px}.c .mt{color:${T.mute};font-size:13px}
.c .o{display:flex;justify-content:space-between;align-items:end;margin-top:16px}.c .o b{font-size:44px;font-weight:800;line-height:1}.c .o span{font-weight:800;color:${T.acc}}
.c .bar{height:4px;border-radius:2px;background:${T.line};margin-top:12px;overflow:hidden}.c .bar i{display:block;height:100%;background:linear-gradient(90deg,${T.acc},${T.acc2});box-shadow:0 0 12px ${T.acc}}
.c.won{box-shadow:0 0 0 1px ${T.acc},0 0 40px ${T.acc}44}.st{font-size:12px;font-weight:800;margin-top:8px}.won .st,.st.won{color:${T.acc}}.lost .st,.st.lost{color:#ff7a7a}
details.why{margin-top:10px;border-top:1px solid ${T.line};padding-top:6px}
details.why summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:14px;min-height:34px}
details.why summary::-webkit-details-marker{display:none}
details.why summary:after{content:"";width:8px;height:8px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .2s;margin-right:4px}
details.why[open] summary:after{transform:rotate(-135deg)}
details.why p{margin:4px 0 8px;color:${T.mute};font-size:14px}
details.why dl{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;margin:0 0 6px;font-size:13px}details.why dt{color:${T.mute}}details.why dd{margin:0;font-weight:700}
.row2{display:grid;grid-template-columns:1.3fr 1fr;gap:16px;margin-top:16px;align-items:start}
.list{padding:8px 18px}.list h3,.kup h3{margin:10px 0 4px}
.li{padding:12px 0;border-bottom:1px solid ${T.line}}.li:last-child{border:0}.li .t{display:flex;justify-content:space-between;gap:10px}.li small{display:block;color:${T.mute}}
.li details.why{border:0;margin:2px 0 0;padding:0}.li details.why summary{min-height:26px;font-size:13px;color:${T.acc};justify-content:flex-start;gap:8px}
.kup{padding:20px}.kup .leg{padding:8px 0;border-bottom:1px solid ${T.line}}.kup .leg .t{display:flex;justify-content:space-between;gap:10px}
.kup .leg details.why{border:0;margin:0;padding:0}.kup .leg details.why summary{min-height:24px;font-size:12px;color:${T.acc};justify-content:flex-start;gap:8px}
.kup .tot{display:flex;justify-content:space-between;align-items:center;margin-top:12px}.kup .tot b{font-size:38px;font-weight:800}.kup button{border:0;border-radius:14px;background:${T.acc};color:${T.onAcc};font:inherit;font-weight:800;padding:12px 18px;cursor:pointer;box-shadow:0 0 24px ${T.acc}66}
.kpi{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:16px}.kpi div{padding:16px;text-align:center}.kpi b{display:block;font-size:32px;font-weight:800;color:${T.acc}}.kpi span{color:${T.mute};font-size:13px}
.rg{color:${T.mute};font-size:12px;margin-top:20px}
@media(max-width:820px){.three,.row2,.kpi{grid-template-columns:1fr}}
${T.rank?'.c h3,.c .lg{padding-right:58px}':''}
${T.css||''}
</style>`);
document.body.innerHTML=`<div class="sky">${T.sky||''}${T.light?'':'<div class="beam a"></div><div class="beam b"></div>'}${T.grid?'<div class="grid"></div>':'<div class="stand"></div>'}${T.snow?'<div class="snow">'+Array.from({length:40},(_,i)=>`<i style="left:${(i*37)%100}%;animation-duration:${6+(i%7)}s;animation-delay:-${i%9}s;opacity:${.3+(i%5)/10}"></i>`).join('')+'</div>':''}</div>
<div class="w"><div class="hd"><b>Kupon <span>Klubben</span></b><span class="age">18+</span></div><nav class="days" id="days"></nav>
<div class="hero"><h1>${T.title}</h1><p id="hp"></p></div><div class="three" id="three"></div>
<div class="row2"><div class="glass list" id="list"></div><div class="glass kup" id="kup"></div></div><div class="kpi" id="kpi"></div><div class="rg" id="rg"></div></div>`;
KK.load().then(d=>{const{esc,dk}=KK;const $=i=>document.getElementById(i);
$('days').innerHTML=d.dates.slice(-7).map(x=>`<a href="?d=${x}" class="${x==d.date?'on':''}">${KK.shortDay(x)}</a>`).join('');
$('hp').textContent=KK.dayName(d.date)+` · ${d.matches.length} kampe · score ${d.score}/10`;
const why=(p,label='Hvorfor?')=>`<details class="why"><summary>${label}</summary><p>${esc(p.why)}</p><dl><dt>Chance</dt><dd>${KK.pct(p)}</dd><dt>Fair odds</dt><dd>${KK.fair(p)}</dd><dt>bet365</dt><dd>${dk(p.odds)}</dd><dt>Bot</dt><dd>${KK.bot(p).e} ${KK.bot(p).name}</dd><dt>Marked</dt><dd>${esc(p.mkt)}</dd></dl></details>`;
$('three').innerHTML=d.top.map((p,i)=>`<div class="glass c ${p.status}">${T.rank?`<span class="rk">0${i+1}</span>`:''}<div class="lg">${esc(p.league)} · ${esc(p.time)} · ${KK.bot(p).e} ${KK.bot(p).name}</div><h3>${esc(p.sel)}</h3><div class="mt">${esc(p.match)}</div><div class="o"><b>${dk(p.odds)}</b><span>${KK.pct(p)}</span></div><div class="bar"><i style="width:${p.prob}%"></i></div><div class="st">${KK.RES[p.status]||''}</div>${why(p,'Hvorfor dette spil?')}</div>`).join('')||'<p>Ingen spil denne dag.</p>';
if(!T.light)document.querySelectorAll('.c').forEach(c=>{c.onpointermove=e=>{if(e.target.closest('details'))return;const r=c.getBoundingClientRect();const x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;c.style.transform=`rotateY(${x*8}deg) rotateX(${-y*8}deg)`};c.onpointerleave=()=>c.style.transform=''});
const ls=d.mix.length?d.mix:d.rest.slice(0,5);
$('list').innerHTML=`<h3>${d.mix.length?'Flere sikre spil':'Andre gode spil'}</h3>`+ls.map(p=>`<div class="li"><div class="t"><span>${esc(p.sel)}<small>${esc(p.match)} · ${KK.pct(p)}</small></span><b>${dk(p.odds)} ${p.status=='won'?'✓':p.status=='lost'?'✗':''}</b></div>${why(p)}</div>`).join('');
const l=d.k2.length?d.k2:d.k1;if(l.length){$('kup').innerHTML=`<h3>Dagens kupon ${KK.kStatus(l)=='won'?'<span class="st won">✓ Vundet</span>':KK.kStatus(l)=='lost'?'<span class="st lost">✗ Tabt</span>':''}</h3>${l.map(p=>`<div class="leg"><div class="t"><span>${esc(KK.b365(p))}</span><b>${dk(p.odds)}</b></div>${why(p)}</div>`).join('')}<div class="tot"><div><b>${dk(KK.kOdds(l))}</b><br><small style="color:${T.mute}">ca. ${Math.round(KK.kProb(l)*100)} % chance</small></div><button id="cp">Kopiér</button></div>`;$('cp').onclick=e=>KK.copy(l,e.target)}else $('kup').remove();
$('kpi').innerHTML=`<div class="glass"><b>${d.safeAll.w}/${d.safeAll.n}</b><span>sikreste gik hjem</span></div><div class="glass"><b>${d.mixAll.pct} %</b><span>sikre spil ramt</span></div><div class="glass"><b>${d.trygW}/${d.trygN}</b><span>trygge kuponer</span></div>`;
$('rg').innerHTML=KK.rg;});
})();
