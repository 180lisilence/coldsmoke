// tiny CDP driver: node cdp.js <url> <waitMs> <expr>
const net = require('net');

async function main() {
  const url = process.argv[2];
  const wait = +(process.argv[3] || 20000);
  const expr = process.argv[4] || '1';

  const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
  const page = targets.find(t => t.type === 'page' && (t.url.startsWith('http://127.0.0.1') || t.url.startsWith('http://localhost'))) || targets.find(t => t.type === 'page' && t.url.startsWith('http'));
  if (!page) throw new Error('no page target');

  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (method, params) => new Promise((res, rej) => {
    const mid = ++id; pending.set(mid, { res, rej });
    ws.send(JSON.stringify({ id: mid, method, params: params || {} }));
  });
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const { res, rej } = pending.get(m.id); pending.delete(m.id);
      m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    }
  });

  await send('Page.enable');
  await send('Page.navigate', { url });
  await send('Page.bringToFront').catch(() => { });
  try { await send('Emulation.setFocusEmulationEnabled', { enabled: true }); } catch (e) { }
  await new Promise(r => setTimeout(r, wait));

  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, userGesture: true });
  const out = r.result && r.result.value !== undefined ? r.result.value : r.result;
  console.log(JSON.stringify(out, null, 1));
  ws.close();
}
main().catch(e => { console.error('ERR', e.message); process.exit(1); });
