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
let routes=0, requests=0;
const elements=new Map();
function element(id){if(!elements.has(id)){
  const el={innerHTML:'',textContent:'',dataset:{},disabled:false};
  el.querySelectorAll=selector=>selector==='.alert-actions'?[{remove:()=>{el.innerHTML=el.innerHTML.replace(/<div class="alert-actions">.*?<\/div>/gs,'')}}]:[];
  elements.set(id,el);
}return elements.get(id);}
const context={document:{getElementById:element,querySelectorAll:()=>[],addEventListener(){}},
  fetch:async()=>{requests++;return{ok:true,json:async()=>fixture}},Date,URL,URLSearchParams,AbortSignal,
  escapeHtml:s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(root,'analytics.js'),'utf8'),context);
vm.runInContext(fs.readFileSync(path.join(root,'dashboard.js'),'utf8'),context);
vm.runInContext('function route(){routes++;renderAnalytics();renderSavedAlerts();analyticsFeedback()}',context);
context.routes=routes;
(async()=>{
  await vm.runInContext('loadDemoData()',context);
  assert.equal(requests,1);
  assert.equal(vm.runInContext('demoMode',context),true);
  assert.equal(vm.runInContext('analyticsSession',context),null);
  assert.equal(vm.runInContext('analyticsResult.predicciones.length',context),6);
  assert.ok(element('analytics-results').innerHTML.includes('simulado'));
  assert.ok(!element('analytics-alert-list').innerHTML.includes('data-analytics-alert='));
  vm.runInContext("demoHorizon='6';demoVariable='nivel_cm';selectDemo()",context);
  assert.equal(vm.runInContext('analyticsResult.predicciones.length',context),1);
  assert.equal(vm.runInContext('analyticsResult.predicciones[0].horizonte',context),6);
  console.log('OK: escenario sintético reproducible, filtros y sin acciones de alerta ni credenciales.');
})().catch(error=>{console.error(error);process.exitCode=1});
