// screenshot: node cap.js <url> <out.png> <waitMs>
const fs = require('fs');
async function main() {
  const url = process.argv[2], out = process.argv[3], wait = +(process.argv[4] || 15000);
  const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
  const page = targets.find(t => t.type === 'page' && (t.url.startsWith('http://127.0.0.1') || t.url.startsWith('http://localhost'))) || targets.find(t => t.type === 'page' && t.url.startsWith('http'));
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (m, p) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method: m, params: p || {} })); });
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); } });
  await send('Page.enable');
  await send('Page.navigate', { url });
  await new Promise(r => setTimeout(r, wait));
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  console.log('saved', out, fs.statSync(out).size);
  ws.close();
}
main().catch(e => { console.error('ERR', e.message); process.exit(1); });
