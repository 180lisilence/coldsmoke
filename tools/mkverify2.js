const fs = require('fs');
function patch(src, dst) {
  let t = fs.readFileSync(src, 'utf8');
  const hAnchor = '      horizon(L, x, z, hc + HREF_SLOPE * z);';
  if (!t.includes(hAnchor)) throw new Error('horizon call missing in ' + src);
  t = t.replace(hAnchor, hAnchor + `
        { const _z = window.__HZ || (window.__HZ = {}); const _a = _z[L.l] || (_z[L.l] = { s: 0, n: 0, s2: 0 });
          _a.s += hzOut[0]; _a.s2 += hzOut[1]; _a.n++; }`);
  const gAnchor = '      for (let gx = gx0; gx <= gx1; gx++) H[row + (gx & 255)] = Course.height(gx * c, z, c) - ref; }';
  t = t.replace(gAnchor, `      for (let gx = gx0; gx <= gx1; gx++) { const _h = Course.height(gx * c, z, c) - ref; H[row + (gx & 255)] = _h;
        const _y = window.__HY || (window.__HY = {}); const _b = _y[L.l] || (_y[L.l] = { s: 0, n: 0 }); _b.s += _h; _b.n++; } }`);
  fs.writeFileSync(dst, t);
  console.log('ok', dst);
}
patch(process.argv[2], process.argv[3]);
