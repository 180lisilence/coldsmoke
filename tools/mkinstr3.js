// instrumented copy v3: per-frame terrain cost + per-level breakdown of the worst frames
const fs = require('fs');
let t = fs.readFileSync('E:/snowychunk/2026snowfirst.html', 'utf8');

const oldUpd = "T.update = function (camX, camZ, force) { let n = 0; for (let l = T.LEVELS - 1; l >= 0; l--) n += updateLevel(T.levels[l], camX, camZ, force); T.lastGen = n; return n; };";
const newUpd = `T.update = function (camX, camZ, force) {
    let n = 0;
    const ft = performance.now(), parts = [];
    for (let l = T.LEVELS - 1; l >= 0; l--) {
      const _t = performance.now(); const _n = updateLevel(T.levels[l], camX, camZ, force); const _d = performance.now() - _t;
      n += _n; parts.push([l, +_d.toFixed(1), _n]);
    }
    const total = performance.now() - ft;
    const TH = window.__TH || (window.__TH = { frames: 0, sum: 0, worst: 0, bad: [] });
    TH.frames++; TH.sum += total;
    if (total > TH.worst) TH.worst = total;
    if (total > 6 && !force && TH.bad.length < 40) TH.bad.push({ t: +(performance.now() / 1000).toFixed(2), ms: +total.toFixed(1), lv: parts.filter(p => p[1] > 0.2) });
    T.lastGen = n; return n;
  };`;
if (!t.includes(oldUpd)) throw new Error('T.update line not found');
t = t.replace(oldUpd, newUpd);
fs.writeFileSync('E:/snowychunk/_perf_C_frames.html', t);
console.log('ok', t.length);
