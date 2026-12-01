// snowychunk optimizer: T1 horizon hot path, T2 staggered terrain levels with frame budget
const fs = require('fs');
const src = process.argv[2], dst = process.argv[3];
let t = fs.readFileSync(src, 'utf8');

// ---------- T1: horizon: incremental clipmap level instead of Math.log2 per step
const oldHorizon = `  function horizon(L, x, z, h0) {
    let hz = -1, inv = 0, d = L.cell * 1.5;
    for (let k = 0; k < 44 && d < 9000; k++, d *= 1.3) {
      const sx = x + sunX * d, sz = z + sunZ * d;
      let m = Math.max(L.l, Math.min(T.LEVELS - 1, Math.floor(Math.log2(d / 3))));
      for (; m < T.LEVELS; m++) {
        const Lm = T.levels[m]; if (!Lm.valid) continue;
        const gx = Math.round(sx / Lm.cell), gz = Math.round(sz / Lm.cell);
        if (gx < Lm.cx - 128 || gx > Lm.cx + 127 || gz < Lm.cz - 128 || gz > Lm.cz + 127) continue;
        const t = (Lm.H[texelIndex(gx, gz)] + HREF_SLOPE * gz * Lm.cell - h0) / d;
        if (t > hz) { hz = t; inv = 1 / d; }
        break;
      }
      if (m >= T.LEVELS) break;
    }
    hzOut[0] = hz; hzOut[1] = inv;
  }`;
const newHorizon = `  // distance at which the clipmap level m+1 takes over: d >= 3 * 2^(m+1)  (floor(log2(d/3)) >= m+1)
  const LV_STEP = new Float64Array(9);
  for (let i = 0; i < 9; i++) LV_STEP[i] = 3 * Math.pow(2, i);
  function horizon(L, x, z, h0) {
    let hz = -1, inv = 0, d = L.cell * 1.5, m = L.l;
    const lv = T.levels, top = T.LEVELS - 1, last = T.LEVELS;
    for (let k = 0; k < 44 && d < 9000; k++, d *= 1.3) {
      const sx = x + sunX * d, sz = z + sunZ * d;
      // (d grows every step, so the level that resolves it only ever moves outward: no log per step)
      while (m < top && d >= LV_STEP[m + 1]) m++;
      for (; m <= top; m++) {
        const Lm = lv[m]; if (!Lm.valid) continue;
        const gx = Math.round(sx / Lm.cell), gz = Math.round(sz / Lm.cell);
        if (gx < Lm.cx - 128 || gx > Lm.cx + 127 || gz < Lm.cz - 128 || gz > Lm.cz + 127) continue;
        const th = (Lm.H[texelIndex(gx, gz)] + HREF_SLOPE * gz * Lm.cell - h0) / d;
        if (th > hz) { hz = th; inv = 1 / d; }
        break;
      }
      if (m >= last) break;
    }
    hzOut[0] = hz; hzOut[1] = inv;
  }`;
if (!t.includes(oldHorizon)) throw new Error('horizon block not found');
t = t.replace(oldHorizon, newHorizon);

// ---------- T2: terrain levels spread over frames: the two finest rings every frame, the rest within a budget
const oldUpdate = "T.update = function (camX, camZ, force) { let n = 0; for (let l = T.LEVELS - 1; l >= 0; l--) n += updateLevel(T.levels[l], camX, camZ, force); T.lastGen = n; return n; };";
const newUpdate = `T.budget = 8;            // ms a frame may spend on terrain before the next ring waits a frame (?tbudget=<ms> to tune)
  { const _q = new URLSearchParams(location.search).get('tbudget'); if (_q && +_q > 0) T.budget = +_q; }
  T.rot = 0;               // where the rings left off
  T.wait = 0;              // frames since a ring beyond the finest was made (so none is left behind)
  T.update = function (camX, camZ, force) {
    let n = 0;
    if (force) {            // a whole new place: every level whole, coarse first (the fine ones read them toward the sun)
      for (let l = T.LEVELS - 1; l >= 0; l--) n += updateLevel(T.levels[l], camX, camZ, true);
      T.rot = 0; T.wait = 0; T.lastGen = n; return n;
    }
    const t0 = performance.now();
    // the finest ring is what the skier stands on: always whole this frame
    n += updateLevel(T.levels[0], camX, camZ, false);
    // the rest are further out (128 m and beyond) and may slip one frame rather than stall this one; the two rings either side of
    // the finest are never left waiting more than two frames
    const ring = T.LEVELS - 1;
    let made = 0;
    for (let k = 0; k < ring; k++) {
      const l = 1 + ((T.rot + k) % ring);
      if (performance.now() - t0 > T.budget && T.wait < 2) break;
      n += updateLevel(T.levels[l], camX, camZ, false); made++;
    }
    T.rot = (T.rot + made) % ring;
    T.wait = made ? 0 : T.wait + 1;
    T.lastGen = n; return n;
  };`;
if (!t.includes(oldUpdate)) throw new Error('T.update not found');
t = t.replace(oldUpdate, newUpdate);

fs.writeFileSync(dst, t);
console.log('patched ->', dst, t.length);
