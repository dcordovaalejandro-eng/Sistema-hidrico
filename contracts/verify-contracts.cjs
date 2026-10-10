// Comprobaciones de contrato sin dependencias. No es un validador completo OAS/JSON Schema.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const read = name => JSON.parse(fs.readFileSync(path.join(__dirname,name),'utf8'));
const api = read('openapi.json');
const iot = read('iot-v1.schema.json');
const ack = read('iot-recepcion.schema.json');
let checks = 0;
function check(condition,label) { assert.ok(condition,label); checks++; }
function walk(value,fn) {
  if (!value || typeof value !== 'object') return;
  fn(value);
  Object.values(value).forEach(v => walk(v,fn));
}
walk(api,node => {
  if (!node.$ref) return;
  check(node.$ref.startsWith('#/'),'Solo referencias internas previstas');
  let target=api;
  for (const key of node.$ref.slice(2).split('/')) target=target?.[key.replace(/~1/g,'/').replace(/~0/g,'~')];
  check(target!==undefined,`Referencia ${node.$ref}`);
});
const ids=new Set();
for (const [url,methods] of Object.entries(api.paths)) {
  for (const operation of Object.values(methods)) {
    check(!ids.has(operation.operationId),'operationId unico'); ids.add(operation.operationId);
    const params=operation.parameters || [];
    for (const match of url.matchAll(/\{(\w+)\}/g)) check(params.some(p=>p.name===match[1] && p.in==='path' && p.required),'Parametro path requerido');
    check(Object.keys(operation.responses).some(c=>c.startsWith('2')),'Respuesta de exito');
  }
}
const embedded={...iot}; delete embedded.$schema;
assert.deepEqual(api.components.schemas.IoTMessage,embedded); checks++;
const trace=api.components.schemas.CalibrationTraceability;
check(trace?.required?.includes('metodo')&&trace?.required?.includes('patron_referencia')&&trace?.required?.includes('proxima_calibracion'),
  'La calibracion requiere metodo, patron trazable y proxima fecha');
// Subconjunto de keywords usado por los ejemplos IoT, no por todo OpenAPI.
function valid(s,v) {
  if (s.const!==undefined && v!==s.const) return false;
  if (s.enum && !s.enum.includes(v)) return false;
  if (s.type) {
    const types=Array.isArray(s.type)?s.type:[s.type];
    if (!types.some(t=>t==='null'?v===null:t==='array'?Array.isArray(v):t==='object'?v!==null && typeof v==='object' && !Array.isArray(v):t==='integer'?Number.isInteger(v):t==='number'?typeof v==='number' && Number.isFinite(v):typeof v===t)) return false;
  }
  if (s.anyOf && !s.anyOf.some(a=>valid(a,v))) return false;
  if (s.oneOf && s.oneOf.filter(a=>valid(a,v)).length!==1) return false;
  if (s.allOf && !s.allOf.every(a=>valid(a,v))) return false;
  if (s.if && !valid(valid(s.if,v)?(s.then||{}):(s.else||{}),v)) return false;
  if (typeof v==='string') {
    if (s.pattern && !new RegExp(s.pattern).test(v)) return false;
    if (s.minLength!==undefined && v.length<s.minLength) return false;
    if (s.maxLength!==undefined && v.length>s.maxLength) return false;
    if (s.format==='date-time' && !Number.isFinite(Date.parse(v))) return false;
  }
  if (typeof v==='number' && ((s.minimum!==undefined && v<s.minimum)||(s.maximum!==undefined && v>s.maximum))) return false;
  if (Array.isArray(v)) {
    if ((s.minItems!==undefined && v.length<s.minItems)||(s.maxItems!==undefined && v.length>s.maxItems)) return false;
    if (s.items && !v.every(x=>valid(s.items,x))) return false;
  }
  if (v!==null && typeof v==='object' && !Array.isArray(v)) {
    if (s.required && !s.required.every(k=>Object.hasOwn(v,k))) return false;
    if (s.additionalProperties===false && Object.keys(v).some(k=>!Object.hasOwn(s.properties||{},k))) return false;
    for (const [k,rule] of Object.entries(s.properties||{})) if (Object.hasOwn(v,k) && !valid(rule,v[k])) return false;
  }
  return true;
}
for (const file of ['telemetria_simulada','reloj_desconocido','estado_simulado']) check(valid(iot,read(`examples/${file}.json`)),file);
check(!valid(iot,read('examples/invalido_valor_nulo.json')),'Rechazar valida sin valor');
check(valid(ack,read('examples/recepcion.json')),'Confirmacion');
check(valid(ack,read('examples/rechazo.json')),'Rechazo correlacionable');
const sample=read('examples/telemetria_simulada.json');
for (const change of [x=>x.schema_version=2,x=>x.uid='no canonica',x=>x.secuencia=1,x=>x.capturado_en=null,x=>x.lecturas[1].contador_epoch=null,x=>x.organizacion_id='1',x=>x.lecturas[0].valor=-1]) {
  const altered=structuredClone(sample); change(altered); check(!valid(iot,altered),'Caso IoT invalido');
}
console.log(`OK: ${ids.size} operaciones, ${Object.keys(api.components.schemas).length} esquemas API, ${checks} comprobaciones estructurales. No prueba endpoints ni reglas de negocio.`);
