// per-texel cost split inside uploadRect (copy of optimized build)
const fs = require('fs');
let t = fs.readFileSync('E:/snowychunk/_perf_D_opt.html', 'utf8');
const oldBlock = `        let ao = 1; const den = Course.treeDensity(x, z);
        if (doAO && den > 0.02) { Course.nearTree(x, z, tn); if (tn.ok) ao = 1 - 0.6 * smooth(tn.r * 2.6, tn.r * 0.5, tn.d); }`;
if (!t.includes(oldBlock)) throw new Error('inline block missing');
const newBlock = `        let ao = 1; const _q = window.__C || (window.__C = { n: 0, td: 0, nt: 0, mw: 0, hz: 0, hgt: 0 });
        { const _a = performance.now(); const den0 = Course.treeDensity(x, z); _q.td += performance.now() - _a; var den = den0; }
        if (doAO && den > 0.02) { const _a = performance.now(); Course.nearTree(x, z, tn); _q.nt += performance.now() - _a; if (tn.ok) ao = 1 - 0.6 * smooth(tn.r * 2.6, tn.r * 0.5, tn.d); }`;
t = t.replace(oldBlock, newBlock);
const oldMw = `        const mw = Course.mountain(x, z);`;
if (!t.includes(oldMw)) throw new Error('mountain line missing');
t = t.replace(oldMw, `        const _a2 = performance.now(); const mw = Course.mountain(x, z); _q.mw += performance.now() - _a2; window.__C.n++;`);
const oldH = `        horizon(L, x, z, hc + HREF_SLOPE * z);`;
t = t.replace(oldH, `        { const _a3 = performance.now(); horizon(L, x, z, hc + HREF_SLOPE * z); _q.hz += performance.now() - _a3; }`);
fs.writeFileSync('E:/snowychunk/_perf_H_split.html', t);
console.log('ok');
