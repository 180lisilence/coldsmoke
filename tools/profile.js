// CPU-profile the running page: node profile.js <url> <warmMs> <sampleMs>
async function main() {
  const url = process.argv[2];
  const warm = +(process.argv[3] || 8000);
  const dur = +(process.argv[4] || 12000);
  const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
  const page = targets.find(t => t.type === 'page' && (t.url.startsWith('http://127.0.0.1') || t.url.startsWith('http://localhost'))) || targets.find(t => t.type === 'page' && t.url.startsWith('http'));
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (method, params) => new Promise((res, rej) => {
    const mid = ++id; pending.set(mid, { res, rej });
    ws.send(JSON.stringify({ id: mid, method, params: params || {} }));
  });
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); }
  });
  await send('Page.enable');
  await send('Page.navigate', { url });
  await new Promise(r => setTimeout(r, +warm));
  await send('Profiler.enable');
  await send('Profiler.setSamplingInterval', { interval: 500 });
  await send('Profiler.start');
  await new Promise(r => setTimeout(r, +dur));
  const { profile } = await send('Profiler.stop');

  const byId = new Map(profile.nodes.map(n => [n.id, n]));
  const self = new Map();
  const dt = profile.timeDeltas || [];
  // weight each sample by its delta, attribute to leaf node
  profile.samples.forEach((sid, i) => {
    const n = byId.get(sid); if (!n) return;
    const key = `${n.callFrame.functionName || '(anon)'} @ ${(n.callFrame.url || '').split('/').pop()}:${n.callFrame.lineNumber + 1}`;
    self.set(key, (self.get(key) || 0) + (dt[i] || 500) / 1000);
  });
  const total = [...self.values()].reduce((a, b) => a + b, 0);
  const top = [...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, 28)
    .map(([k, v]) => `${(v).toFixed(0).padStart(6)} ms  ${(v / total * 100).toFixed(1).padStart(5)}%  ${k}`);
  console.log(`total sampled ${total.toFixed(0)} ms`);
  console.log(top.join('\n'));
  ws.close();
}
main().catch(e => { console.error('ERR', e.message); process.exit(1); });
