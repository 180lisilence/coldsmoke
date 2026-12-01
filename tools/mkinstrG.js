// wrap Terrain.update call in the optimized build to get per-frame terrain CPU cost
const fs = require('fs');
let t = fs.readFileSync(process.argv[2] || 'E:/snowychunk/_perf_D_opt.html', 'utf8');
const a = 'if (draw !== false) Terrain.update(cp[0], cp[2]);';
if (!t.includes(a)) throw new Error('call anchor missing');
t = t.replace(a, `if (draw !== false) { const _t = performance.now(); Terrain.update(cp[0], cp[2]); const _d = performance.now() - _t;
    const G = window.__TG || (window.__TG = { frames: 0, sum: 0, worst: 0, over6: 0, hist: [0, 0, 0, 0, 0, 0] }); G.frames++; G.sum += _d; if (_d > G.worst) G.worst = _d; if (_d > 6) G.over6++; G.hist[Math.min(5, Math.floor(_d / 3))]++; }`);
fs.writeFileSync(process.argv[3] || 'E:/snowychunk/_perf_G_terrtime.html', t);
console.log('ok', t.length);
