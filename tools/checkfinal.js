const fs = require('fs');
const p = 'E:/snowychunk/2026snowsecond.html';
const t = fs.readFileSync(p, 'utf8');
console.log('bytes', fs.statSync(p).size);
console.log('has T.budget  :', t.includes('T.budget = 8'));
console.log('has tbudget   :', t.includes("get('tbudget')"));
console.log('old Math.log2 :', t.includes('Math.log2(d / 3)'));
console.log('LV_STEP table :', t.includes('LV_STEP'));
console.log('rot/queue     :', t.includes('T.rot'));
