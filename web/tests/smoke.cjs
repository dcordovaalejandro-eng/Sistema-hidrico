// Checks rendering and filtering logic, not browser layout or DOM interaction.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    innerHTML: '', textContent: '', value: '', style: {}, dataset: {},
    classList: { toggle() {}, remove() {} },
    setAttribute() {}, addEventListener() {},
  });
  return elements.get(id);
}
const context = {
  document: { getElementById: element, querySelectorAll: () => [],
    addEventListener() {}, body: { classList: { toggle() {} } } },
  location: { hash: '', pathname:'/dashboard' }, window: { addEventListener() {} },
  localStorage: { getItem: () => null }, setTimeout, clearTimeout,
  dashboardState:{user:{nombre:'Ana'},orgs:[],installations:[],org:'',installation:''},
  dashOptions:()=>'<option value="">Seleccionar</option>',
  dashboardSettingsPage:()=>'<section>'+'.'.repeat(150)+'</section>',
  dashboardEmptyState:()=>'<section>'+'.'.repeat(150)+'</section>',
  bootstrapDashboard(){},
};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../analytics.js'), 'utf8'), context);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../dashboard.js'), 'utf8'), context);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../app.js'), 'utf8'), context);
for (const route of ['dashboard', 'patrones', 'predicciones', 'riesgos', 'alertas', 'historial', 'configuracion']) {
  context.location.hash = '#' + route;
  vm.runInContext('route()', context);
  assert.ok(element('page-content').innerHTML.length > 100, route);
}
assert.ok(context.sensorRows('SF-002').includes('Sensor de flujo'));
assert.ok(!context.sensorRows('SF-002').includes('Sensor de presión'));
assert.ok(context.sensorRows('inexistente').includes('No hay sensores'));
assert.ok(context.alertRows('critical').includes('Presión baja'));
assert.ok(!context.alertRows('critical').includes('Turbidez elevada'));
assert.notEqual(context.chartSvg('level', '24'), context.chartSvg('level', '7'));
assert.notEqual(context.chartSvg('flow', '24'), context.chartSvg('flow', '30'));
assert.equal(context.escapeHtml('<script>'), '&lt;script&gt;');
assert.ok(context.predictiveCard().includes('FUENTE REAL'));
assert.ok(context.predictiveCard().includes('Origen de datos'));
assert.ok(!context.predictiveCard().includes('Datos de prueba'));
assert.ok(!context.predictiveCard().includes('6.4%'));
console.log('OK: vistas reales, filtros, periodos y escape de texto.');
