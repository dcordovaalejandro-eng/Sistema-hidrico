const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
for(const name of ['dashboard.js','analytics.js','app.js','data/demo.json'])
  assert.equal(fs.existsSync(path.join(root,name)),false,name+' no debe publicarse');
const landing=fs.readFileSync(path.join(root,'index.html'),'utf8');
const portal=fs.readFileSync(path.join(root,'portal.js'),'utf8');
const redirect=fs.readFileSync(path.join(root,'dashboard.html'),'utf8');
assert.ok(!landing.includes('href="dashboard.html"'));
assert.ok(redirect.includes('url=portal.html'));
assert.ok(!portal.includes("select('origen','Origen',['real','simulado'])"));
assert.ok(portal.includes("data.origen='real'"));
console.log('OK: la web pública no expone el dashboard ni datos demo.');
