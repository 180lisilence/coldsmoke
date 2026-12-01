// instrumented copy v2: per-level terrain timing only (+ error stack capture)
const fs = require('fs');
let t = fs.readFileSync('E:/snowychunk/2026snowfirst.html', 'utf8');

const oldUpd = "T.update = function (camX, camZ, force) { let n = 0; for (let l = T.LEVELS - 1; l >= 0; l--) n += updateLevel(T.levels[l], camX, camZ, force); T.lastGen = n; return n; };";
const newUpd = `T.update = function (camX, camZ, force) {
    let n = 0;
    for (let l = T.LEVELS - 1; l >= 0; l--) {
      const _t = performance.now(); const _n = updateLevel(T.levels[l], camX, camZ, force); const _d = performance.now() - _t;
      n += _n;
      const st = window.__TU || (window.__TU = {});
      const a = st[l] || (st[l] = { calls: 0, ms: 0, texels: 0, worst: 0, over8: 0 });
      a.calls++; a.ms += _d; a.texels += _n; if (_d > a.worst) a.worst = _d; if (_d > 8) a.over8++;
    }
    const g = window.__TUg || (window.__TUg = { ms: 0, frames: 0, over8: 0, worst: 0, hist: [0, 0, 0, 0, 0] });
    g.frames++; g.ms += 0;
    T.lastGen = n; return n;
  };`;
if (!t.includes(oldUpd)) throw new Error('T.update line not found');
t = t.replace(oldUpd, newUpd);

t = t.replace('function reportError(e) {', 'function reportError(e) { window.__lastErr = e;');

fs.writeFileSync('E:/snowychunk/_perf_B_instr.html', t);
console.log('ok', t.length);
