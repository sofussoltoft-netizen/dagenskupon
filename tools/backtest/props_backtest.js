(() => {
const D = window.__D.slice().sort((a, b) => a[2] - b[2]);
// columns
const UT=0,EV=1,TS=2,TM=3,OP=4,HM=5,PL=6,POS=7,ST=8,MIN=9,SOT=10,SH=11,FO=12,WF=13,TK=14,OFF=15,Y=16,R=17;
// team-match aggregates
const tm = {};
for (const r of D) { const k = r[EV] + '_' + r[TM]; tm[k] = tm[k] || { ev: r[EV], ts: r[TS], ut: r[UT], tm: r[TM], op: r[OP], sot: 0, y: 0, fo: 0, wf: 0 };
  tm[k].sot += r[SOT]; tm[k].y += r[Y] + r[R]; tm[k].fo += r[FO]; tm[k].wf += r[WF]; }
const TM_ = Object.values(tm).sort((a, b) => a.ts - b.ts);
const hist={},lg={};for(const t of TM_){hist[t.ut+"_"+t.tm]=[];lg[t.ut]={n:0,sot:0,y:0};}
const P = {};
for (const t of TM_) { const opp = tm[t.ev + '_' + t.op]; if (!opp) continue;
  const h = hist[t.ut + '_' + t.tm]; const L = lg[t.ut];
  const m = (f) => h.length ? h.reduce((s, x) => s + f(x), 0) / h.length : null;
  P[t.ev + '_' + t.tm] = { n: h.length, concSOT: m(x => x.concSOT), k: m(x => x.k), ko: m(x => x.ko), wf: m(x => x.wf), fo: m(x => x.fo),
    lgSOT: L.n ? L.sot / L.n : null, lgY: L.n ? L.y / L.n : null };
  h.push({ concSOT: opp.sot, k: t.y, ko: opp.y, wf: t.wf, fo: t.fo }); L.n++; L.sot += t.sot; L.y += t.y; }

const fact = n => { let f = 1; for (let i = 2; i <= n; i++) f *= i; return f; };
const pois_ge = (lam, k) => { let c = 0; for (let i = 0; i < k; i++) c += Math.exp(-lam) * Math.pow(lam, i) / fact(i); return 1 - c; };
const nb_ge = (mu, k, v) => { if (v <= 1.001) return pois_ge(mu, k); const r = mu / (v - 1), p = r / (r + mu); let c = 0;
  const lg_ = x => { // lgamma
    const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    let y = x, t = x + 5.5; t -= (x + 0.5) * Math.log(t); let s = 1.000000000190015; for (const gg of g) s += gg / ++y; return -t + Math.log(2.5066282746310005 * s / x); };
  for (let i = 0; i < k; i++) c += Math.exp(lg_(i + r) - lg_(r) - lg_(i + 1) + r * Math.log(p) + i * Math.log(1 - p)); return 1 - c; };

const ph = {}; const rows = [];
for (const r of D) {
  const key = r[UT] + '_' + r[PL]; const h = ph[key] = ph[key] || [];
  const app = h.filter(x => x.min > 0);
  if (r[ST] === 1 && r[MIN] > 0 && app.length >= 5 && r[POS] !== 'G') {
    const tmin = app.reduce((s, x) => s + x.min, 0);
    const starts = app.filter(x => x.st).slice(-5);
    const expMin = starts.length ? starts.reduce((s, x) => s + x.min, 0) / starts.length : 70;
    const sot90 = app.reduce((s, x) => s + x.sot, 0) / tmin * 90;
    const last5 = app.slice(-5);
    const pt = P[r[EV] + '_' + r[OP]]; const own = P[r[EV] + '_' + r[TM]];
    const oppAdj = (pt && pt.n >= 3 && pt.lgSOT) ? pt.concSOT / pt.lgSOT : 1;
    const homeAdj = r[HM] ? 1.06 : 0.94;
    rows.push({ sot: r[SOT], y: r[Y] + r[R] > 0 ? 1 : 0, sot90, expMin, last5, app, oppAdj, homeAdj, pt, own,
      yel: app.reduce((s, x) => s + x.y, 0), apps: app.length, fo90: app.reduce((s, x) => s + x.fo, 0) / tmin * 90, pos: r[POS], half: r[TS] });
  }
  h.push({ min: r[MIN], sot: r[SOT], st: r[ST], y: r[Y] + r[R], fo: r[FO] });
}
const tsSplit = rows.map(x => x.half).sort((a, b) => a - b)[Math.floor(rows.length / 2)];
const ll = (p, y) => { p = Math.min(1 - 1e-4, Math.max(1e-4, p)); return -(y * Math.log(p) + (1 - y) * Math.log(1 - p)); };
const out = { n: rows.length };
function evalM(name, fn, k, filt) {
  let L = 0, n = 0; const bins = {};
  for (const x of rows) { if (filt && !filt(x)) continue; const p = fn(x, k); const y = x.sot >= k ? 1 : 0; L += ll(p, y); n++;
    const b = Math.min(9, Math.floor(p * 10)); bins[b] = bins[b] || [0, 0, 0]; bins[b][0]++; bins[b][1] += p; bins[b][2] += y; }
  const cal = Object.keys(bins).sort().map(b => [+b / 10, bins[b][0], +(bins[b][1] / bins[b][0]).toFixed(3), +(bins[b][2] / bins[b][0]).toFixed(3)]).filter(z => z[1] >= 50);
  return { name, k, ll: +(L / n).toFixed(4), n, cal };
}
const base = (x, k) => { const lam = x.sot90 * x.expMin / 90; return pois_ge(lam, k); };
const M = {
  'last5': (x, k) => (x.last5.filter(z => z.sot >= k).length + 0.5) / 6,
  'saeson': base,
  'v1': (x, k) => { const pm = base(x, k); const hits = x.last5.filter(z => z.sot >= k).length; return 0.6 * pm + 0.4 * (hits + 8 * pm) / (5 + 8); },
  'v1+modst': (x, k) => { const lam = x.sot90 * x.expMin / 90 * Math.sqrt(x.oppAdj); const pm = pois_ge(lam, k); const hits = x.last5.filter(z => z.sot >= k).length; return 0.6 * pm + 0.4 * (hits + 8 * pm) / 13; },
  'saeson+modst(lin)': (x, k) => pois_ge(x.sot90 * x.expMin / 90 * x.oppAdj, k),
  'saeson+modst+hjem': (x, k) => pois_ge(x.sot90 * x.expMin / 90 * x.oppAdj * x.homeAdj, k),
  'krympet+modst+hjem': (x, k) => { const s = (x.sot90 * x.apps + 0.9 * 6) / (x.apps + 6); return pois_ge(s * x.expMin / 90 * x.oppAdj * x.homeAdj, k); },
  'krympet+modst+hjem NB1.15': (x, k) => { const s = (x.sot90 * x.apps + 0.9 * 6) / (x.apps + 6); return nb_ge(s * x.expMin / 90 * x.oppAdj * x.homeAdj, k, 1.15); },
  'krympet+modst+hjem NB1.3': (x, k) => { const s = (x.sot90 * x.apps + 0.9 * 6) / (x.apps + 6); return nb_ge(s * x.expMin / 90 * x.oppAdj * x.homeAdj, k, 1.3); },
};
out.sot = [];
for (const k of [1, 2]) for (const [nm, fn] of Object.entries(M)) { const r = evalM(nm, fn, k); if (nm.startsWith('krympet') || nm === 'v1') out.sot.push(r); else out.sot.push({ name: r.name, k, ll: r.ll, n: r.n }); }
// yellow cards
function evalY(name, fn) { let L = 0, n = 0; const bins = {}; for (const x of rows) { const p = fn(x); L += ll(p, x.y); n++; const b = Math.min(9, Math.floor(p * 20)); bins[b] = bins[b] || [0, 0, 0]; bins[b][0]++; bins[b][1] += p; bins[b][2] += x.y; }
  return { name, ll: +(L / n).toFixed(4), n, cal: Object.keys(bins).sort((a, b) => a - b).map(b => [+b / 20, bins[b][0], +(bins[b][1] / bins[b][0]).toFixed(3), +(bins[b][2] / bins[b][0]).toFixed(3)]).filter(z => z[1] >= 50) }; }
const yrate = x => (x.yel + 0.45) / (x.apps + 3);
const teamScale = x => { if (!x.own || !x.pt || x.own.n < 3 || !x.own.k) return 1; const exp = 0.5 * x.own.k + 0.5 * x.pt.ko; return Math.max(0.7, Math.min(1.4, exp / x.own.k)); };
const Y = {
  'v1': x => 1 - Math.exp(-yrate(x) * 0.95),
  'v2 holdskala': x => 1 - Math.exp(-yrate(x) * 0.95 * teamScale(x)),
  'v2 + frispark': x => { const r = 0.6 * yrate(x) + 0.4 * x.fo90 * 0.11; return 1 - Math.exp(-r * 0.95 * teamScale(x)); },
  'v2 + frispark + modst. driblere': x => { const r = 0.6 * yrate(x) + 0.4 * x.fo90 * 0.11; const wf = (x.pt && x.pt.wf && x.own && x.own.n >= 3) ? x.pt.wf / 11.5 : 1; return 1 - Math.exp(-r * 0.95 * teamScale(x) * Math.sqrt(wf)); },
};
out.yellow = Object.entries(Y).map(([n, f]) => evalY(n, f));
// base rate yellow + empirical fouls->yellow coefficient
out.ybase = rows.reduce((s, x) => s + x.y, 0) / rows.length;
out.fo90 = rows.reduce((s, x) => s + x.fo90, 0) / rows.length;
window.__OUT = out; return JSON.stringify({ n: out.n, ybase: out.ybase.toFixed(3), fo90: out.fo90.toFixed(2) });
})()
