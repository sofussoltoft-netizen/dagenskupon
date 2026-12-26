// Færdige fodboldkampe fra ESPN (bruges af den timevise afregning, fra 26/12).
// Frederik 26/12 15:27: "en gang i timen må du gerne opdatere siden med hvilke odds er gået hjem".
// Køres i en espn.com-fane i Chrome: eval(denne fil); kkRes(['eng.1','eng.2'],'20261226') -> window._RES (og window._t='done N').
// Resultatet er pr. kamp: hold, mål, hjørnespark, gule og røde kort, skud på mål, offside, tacklinger og spillernes
// skud på mål og kort (ESPN har ikke tacklinger pr. spiller). Kun kampe med status STATUS_FULL_TIME (slut efter 90 min. + tillæg).
window.kkRes = async (lgs, ymd) => {
  window._t = 'run'; const out = {};
  const num = (st, k) => { const s = (st || []).find(x => x.name == k); return s ? +s.displayValue || 0 : 0 };
  for (const lg of lgs) {
    const sb = await (await fetch('https://site.api.espn.com/apis/site/v2/sports/soccer/' + lg + '/scoreboard?dates=' + ymd)).json();
    for (const e of sb.events || []) {
      if (e.status.type.name != 'STATUS_FULL_TIME') continue;
      const d = await (await fetch('https://site.api.espn.com/apis/site/v2/sports/soccer/' + lg + '/summary?event=' + e.id)).json();
      const comp = e.competitions[0], T = {}, P = [];
      for (const c of comp.competitors) T[c.homeAway] = { team: c.team.displayName, g: +c.score };
      for (const t of (d.boxscore && d.boxscore.teams) || []) {
        const s = T[t.homeAway]; if (!s) continue; const st = t.statistics;
        Object.assign(s, { c: num(st, 'wonCorners'), yc: num(st, 'yellowCards'), rc: num(st, 'redCards'), sot: num(st, 'shotsOnTarget'), off: num(st, 'offsides'), tk: num(st, 'totalTackles') })
      }
      for (const r of d.rosters || []) for (const p of r.roster || []) {
        const st = p.stats || []; P.push({ n: p.athlete && p.athlete.displayName, side: r.homeAway, st: !!p.starter, app: num(st, 'appearances') || (p.starter ? 1 : 0) || num(st, 'subIns'), sot: num(st, 'shotsOnTarget'), yc: num(st, 'yellowCards'), rc: num(st, 'redCards') })
      }
      out[e.id] = { lg, date: ymd, T, P };
    }
  }
  window._RES = out; window._t = 'done ' + Object.keys(out).length; return out
};
