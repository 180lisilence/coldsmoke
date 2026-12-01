// extract inline scripts and syntax-check them
const fs = require('fs'), cp = require('child_process');
const file = process.argv[2];
const html = fs.readFileSync(file, 'utf8');
const re = /<script\b[^>]*>([\s\S]*?)<\/script>/gi;
let m, i = 0;
while ((m = re.exec(html))) {
  const body = m[1];
  if (body.length < 2000) continue;
  const p = `E:/snowychunk/_chk_${i}.mjs`;
  fs.writeFileSync(p, body);
  try { cp.execSync(`node --check ${p}`, { stdio: 'pipe' }); console.log(`script ${i}: ok (${body.length})`); }
  catch (e) { console.log(`script ${i}: SYNTAX ERROR (${body.length})\n` + (e.stderr || '').toString().split('\n').slice(0, 6).join('\n')); }
  i++;
}
console.log('checked', i);
