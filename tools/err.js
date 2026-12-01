// capture uncaught errors: node err.js <url> <waitMs>
async function main() {
  const url = process.argv[2], wait = +(process.argv[3] || 12000);
  const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
  const page = targets.find(t => t.type === 'page' && !t.url.startsWith('edge://')) || targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (m, p) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method: m, params: p || {} })); });
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); } });
  await send('Page.enable');
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `window.__errs=[];addEventListener('error',e=>{__errs.push((e.message||'')+' @ '+(e.lineno||0)+'\\n'+((e.error&&e.error.stack)||'').split('\\n').slice(0,4).join('\\n'))});
             addEventListener('unhandledrejection',e=>{__errs.push('reject: '+((e.reason&&e.reason.message)||e.reason))});`
  });
  await send('Page.navigate', { url });
  await new Promise(r => setTimeout(r, wait));
  const r = await send('Runtime.evaluate', { expression: 'JSON.stringify(window.__errs.slice(0,5))', returnByValue: true });
  console.log(r.result.value);
  ws.close();
}
main().catch(e => { console.error('ERR', e.message); process.exit(1); });
