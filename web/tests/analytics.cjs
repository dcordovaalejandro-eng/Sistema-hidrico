// Prueba del flujo de consulta y renderizado; no sustituye QA visual en navegador.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const elements=new Map();
function element(id){if(!elements.has(id))elements.set(id,{textContent:'',innerHTML:'',dataset:{}});return elements.get(id);}
let requests=[];
const point={fecha_estimada:'2026-01-08T00:00:00Z',estimado:15,limite_inferior:10,limite_superior:20};
const risk={...point,ventana_horas:24,tipo_alerta:'nivel_bajo',severidad:'high',probabilidad:.85,mensaje:'Revisar <sensor>'};
const prediction={...point,variable:'nivel_cm',punto_id:'1',sensor_id:'2',horizonte:24,serie:[point],historial:[{fecha:'2026-01-07T00:00:00Z',valor:80}],metricas:{mae:1,mae_baseline:12,muestras_evaluacion:24}};
const context={document:{getElementById:element,querySelectorAll:()=>[],addEventListener(){}},URL,URLSearchParams,Date,AbortSignal,
  escapeHtml:s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),
  fetch:async(url,options)=>{requests.push([url,options]);const data=url.includes('/patterns?')?{estado:'historial insuficiente',instalacion_id:'1',origen:'real',patrones:[]}:url.includes('/predictions?')?{estado:'disponible',datos:[prediction],riesgos:[risk]}:{datos:[]};return{ok:true,json:async()=>data};}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../analytics.js'),'utf8'),context);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../dashboard.js'),'utf8'),context);
vm.runInContext('function route(){renderAnalytics();renderSavedAlerts();analyticsFeedback();}',context);
(async()=>{
  vm.runInContext("analyticsSession={api:'http://localhost:8000',installation:'1',origin:'real',horizon:'24',days:'14',token:'test-memory-token'}",context);
  await vm.runInContext('loadAnalytics()',context);
  assert.equal(requests.length,3);
  assert.ok(requests.every(([url,options])=>url.includes('instalacion_id=1')&&options.headers.Authorization==='Bearer test-memory-token'));
  assert.equal(element('analytics-results').dataset.risk,'riesgo'); // Riesgo calculado aunque no se hayan persistido alertas.
  assert.ok(element('analytics-results').innerHTML.includes('85% (heurística)'));
  assert.ok(element('analytics-results').innerHTML.includes('Revisar &lt;sensor&gt;'));
  assert.ok(element('analytics-results').innerHTML.includes('No calibrada'));
  assert.ok(element('analytics-results').innerHTML.includes('<polyline'));
  context.fetch=async()=>({ok:false,status:401});
  await vm.runInContext('loadAnalytics()',context);
  assert.equal(element('analytics-feedback').textContent,'Sesión vencida o token inválido.');
  assert.equal(vm.runInContext('analyticsResult',context),null);
  // Una respuesta lenta de la instalación anterior no reemplaza la sesión nueva.
  let releaseOld;
  context.fetch=async(url)=>{
    const installation=new URL(url).searchParams.get('instalacion_id');
    if(installation==='1'&&url.includes('/patterns?'))await new Promise(resolve=>releaseOld=resolve);
    const data=url.includes('/patterns?')?{instalacion_id:installation,origen:'real',patrones:[]}:
      url.includes('/predictions?')?{estado:'disponible',datos:[prediction],riesgos:[risk]}:{datos:[]};
    return {ok:true,json:async()=>data};
  };
  const oldRequest=vm.runInContext('loadAnalytics()',context);
  vm.runInContext("analyticsSession={...analyticsSession,installation:'2'}",context);
  await vm.runInContext('loadAnalytics()',context);
  releaseOld();await oldRequest;
  assert.equal(vm.runInContext('analyticsResult.instalacion_id',context),'2');
  vm.runInContext("alertFilters={estado:'resuelta',severidad:'high',tipo_alerta:'nivel_bajo'};alertPage=1",context);
  assert.equal(vm.runInContext('alertQuery().offset',context),20);
  assert.equal(vm.runInContext('alertQuery().estado',context),'resuelta');
  console.log('OK: consulta autenticada, riesgo calculado, gráficos, escape y sesión vencida.');
})().catch(error=>{console.error(error);process.exitCode=1;});
