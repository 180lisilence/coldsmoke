// timeline of hitches: node hitch.js <url> <waitMs> <measureMs>
const expr = (dur) => `new Promise(res=>{
  const out={frames:[],longtasks:[],scroll:[]};
  let last=0,t0=performance.now();
  try{new PerformanceObserver(l=>{for(const e of l.getEntries())out.longtasks.push({s:+(e.startTime-t0).toFixed(0),d:+e.duration.toFixed(0)});}).observe({entryTypes:['longtask']});}catch(e){}
  function f(n){
    const now=performance.now();
    if(!last){last=now;t0=now;}
    else{const d=now-last;last=now;if(d>40)out.frames.push({s:+(now-t0).toFixed(0),d:+d.toFixed(1)});}
    if(now-t0<${dur}){out.n=(out.n||0)+1;requestAnimationFrame(f);}else res(JSON.stringify({frames:out.n,length:+(now-t0).toFixed(0),bad:out.frames.sort((a,b)=>b.d-a.d).slice(0,15),longtasks:out.longtasks.slice(0,15),count:out.frames.length}));
  }
  requestAnimationFrame(f);
})`;

async function main() {
  const url = process.argv[2], warm = +(process.argv[3] || 10000), dur = +(process.argv[4] || 25000);
  const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
  const page = targets.find(t => t.type === 'page' && (t.url.startsWith('http://127.0.0.1') || t.url.startsWith('http://localhost'))) || targets.find(t => t.type === 'page' && t.url.startsWith('http'));
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (m, p) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method: m, params: p || {} })); });
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); } });
  await send('Page.enable');
  await send('Page.navigate', { url });
  await send('Page.bringToFront').catch(() => { });
  try { await send('Emulation.setFocusEmulationEnabled', { enabled: true }); } catch (e) { }
  await new Promise(r => setTimeout(r, warm));
  const r = await send('Runtime.evaluate', { expression: expr(dur), awaitPromise: true, returnByValue: true });
  console.log(JSON.stringify(r.result.value));
  ws.close();
}
main().catch(e => { console.error('ERR', e.message); process.exit(1); });
