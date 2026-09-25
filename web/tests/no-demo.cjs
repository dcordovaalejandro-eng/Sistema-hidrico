const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
for(const name of ['dashboard.js','analytics.js','app.js','data/demo.json'])
  assert.equal(fs.existsSync(path.join(root,name)),false,name+' no debe publicarse');
const landing=fs.readFileSync(path.join(root,'index.html'),'utf8');
const portal=fs.readFileSync(path.join(root,'portal.js'),'utf8');
const redirect=fs.readFileSync(path.join(root,'dashboard.html'),'utf8');
const demo=fs.readFileSync(path.join(root,'demo.html'),'utf8');
assert.ok(landing.includes('href="demo.html"'));
assert.ok(redirect.includes('url=demo.html'));
assert.ok(demo.includes('DEMOSTRACIÓN · DATOS SIMULADOS'));
assert.ok(demo.includes('solo lectura'));
assert.ok(!portal.includes("select('origen','Origen',['real','simulado'])"));
assert.ok(portal.includes("data.origen='real'"));
console.log('OK: demo simulada separada del portal real.');
