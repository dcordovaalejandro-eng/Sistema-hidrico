const test = require('node:test');
const assert = require('node:assert/strict');

const { buildDemoMetrics, buildDemoAlerts } = require('./demoData');

test('buildDemoMetrics crea métricas a partir del escenario demo', () => {
  const metrics = buildDemoMetrics({
    patrones: [{ consumo_real: 85.3, consumo_esperado: 54.7 }],
    predicciones: [{ variable: 'consumo_l', estimado: 72.4, limite_inferior: 48.6, limite_superior: 96.2 }],
    alertas: [{ severidad: 'high', mensaje: 'Consumo elevado persistente.' }],
  });

  assert.equal(metrics[0].label, 'Nivel');
  assert.equal(metrics[1].label, 'Consumo');
  assert.ok(metrics.some((metric) => metric.label === 'Alertas'));
  assert.equal(metrics[1].suffix, 'L/min');
});

test('buildDemoAlerts normaliza severidades y mensajes del escenario web', () => {
  const alerts = buildDemoAlerts([
    {
      id: 'demo-24-1',
      severidad: 'high',
      mensaje: 'Consumo elevado persistente; revisar demanda.',
      estado: 'activa',
      fecha_estimada: '2026-09-24T17:00:00Z',
      ventana_horas: 24,
    },
  ]);

  assert.equal(alerts[0].title, 'Consumo elevado persistente; revisar demanda.');
  assert.equal(alerts[0].severity, 'alta');
  assert.equal(alerts[0].status, 'Activa');
});
