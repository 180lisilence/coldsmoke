// append a frame-time probe to a snow HTML file (keeps everything else untouched)
const fs = require('fs');
const src = process.argv[2], dst = process.argv[3];
let t = fs.readFileSync(src, 'utf8');
if (t.includes('window.__P')) { console.log('probe already present'); }
else {
  const probe = `
<script>
(function(){
  const S={frames:[],stalls:[],t0:performance.now(),warm:5000};
  let last=0;
  function f(){
    requestAnimationFrame(f);
    const now=performance.now();
    if(!last){last=now;return;}
    const d=now-last; last=now;
    if(now-S.t0<S.warm) return;
    if(d>250){S.stalls.push(+d.toFixed(1));return;}
    S.frames.push(d);
  }
  requestAnimationFrame(f);
  window.__P={S,summary(){
    const a=S.frames.slice(); if(!a.length) return {n:0,stalls:S.stalls.length};
    a.sort((x,y)=>x-y); const q=p=>+a[Math.min(a.length-1,Math.floor(a.length*p))].toFixed(2);
    const avg=a.reduce((x,y)=>x+y,0)/a.length;
    return {n:a.length,avg:+avg.toFixed(2),p50:q(.5),p95:q(.95),p99:q(.99),max:q(1),
            long33:a.filter(x=>x>33.4).length,long50:a.filter(x=>x>50).length,
            stalls:S.stalls.length,worstStall:Math.max(0,...S.stalls),fps:+(1000/avg).toFixed(1)};
  },reset(){S.frames.length=0;S.stalls.length=0;S.t0=performance.now();}};
})();
</script>
`;
  t = t.replace(/<\/body>/i, probe + '</body>');
  if (!t.includes('window.__P')) t = t + probe;   // no </body> in this build
}
fs.writeFileSync(dst, t, 'utf8');
console.log('written', dst, fs.statSync(dst).size);
