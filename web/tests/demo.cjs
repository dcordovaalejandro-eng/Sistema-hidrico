const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.join(__dirname,'..');
const fixture=JSON.parse(fs.readFileSync(path.join(root,'data/demo.json'),'utf8'));
const raw=JSON.parse(fs.readFileSync(path.join(root,'../backend/fixtures/demo_measurements.json'),'utf8'));
assert.equal(fixture.measurement_count,1440);
assert.equal(fixture.seed,20260925);
assert.equal(raw.measurements.length,fixture.measurement_count);
assert.ok(raw.measurements.every(r=>r.origen==='simulado'&&r.calidad==='valida'&&r.instalacion_id==='demo-1'&&r.timestamp&&r.variable&&Number.isFinite(r.valor)));
for(const h of ['6','12','24']){
  const run=fixture.runs[h];
  assert.equal(run.origen,'simulado');
  assert.equal(run.estado,'disponible');
  assert.equal(run.predicciones.length,6);
  assert.ok(run.alertas.length>=1);
  assert.ok(run.predicciones.every(p=>p.metricas.muestras_evaluacion>=6));
}
const dashboard=fs.readFileSync(path.join(root,'dashboard.js'),'utf8');
const html=fs.readFileSync(path.join(root,'dashboard.html'),'utf8');
assert.ok(!dashboard.includes('analytics-demo-toggle'));
assert.ok(!dashboard.includes('Datos de prueba'));
assert.ok(html.includes('dashboard-session.js'));
console.log('OK: demo reproducible separada y dashboard reservado para datos reales.');
