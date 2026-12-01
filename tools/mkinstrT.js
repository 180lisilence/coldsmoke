// stage timers inside tick (for a copy of the optimized build)
const fs = require('fs');
let t = fs.readFileSync('E:/snowychunk/_perf_D_opt.html', 'utf8');

const startAnchor = 'function tick(dt, draw) {\n';
if (!t.includes(startAnchor)) throw new Error('tick not found');
t = t.replace(startAnchor, startAnchor + '  const _tt0 = performance.now(); let _tp = _tt0; const _acc = [];\n');
const mark = ' { const _n = performance.now(); _acc.push(+(_n - _tp).toFixed(1)); _tp = _n; }';
const anchors = [
  '  Game.update(dt);',
  '  Tracks.step(Game.root, Game.pose, S);',
  '  if (draw !== false) Terrain.update(cp[0], cp[2]);',
  '  Deer.update(dt, App.t);',
  '  Render.computeGlobals(App.t, dt, st);',
  '  for (const f of App.onTick) f(dt, draw !== false);',
  '  if (draw !== false) Render.render();',
];
for (const a of anchors) {
  if (!t.includes(a)) throw new Error('anchor missing: ' + a);
  t = t.replace(a, a + mark);
}
// record the slow ones (labels: game, tracks, terrain, body, sky, events, render)
t = t.replace('  if (draw !== false) Render.render();' + mark, '  if (draw !== false) Render.render();' + mark +
  `\n  { const _all = performance.now() - _tt0; const K = window.__TK || (window.__TK = { frames: 0, slow: [], names: ['game', 'tracks', 'terrain', 'body', 'sky', 'events', 'render'] }); K.frames++; if (_all > 7 && K.slow.length < 60) K.slow.push([+_all.toFixed(1), ..._acc]); }`);

fs.writeFileSync('E:/snowychunk/_perf_F_stages.html', t);
console.log('ok', t.length);
