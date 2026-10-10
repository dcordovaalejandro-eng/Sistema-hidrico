const test = require('node:test');
const assert = require('node:assert/strict');

const {
  latestReadings,
  buildDashboardMetrics,
  formatIncident,
  formatPredictiveRisk,
  formatMeasurementTime,
  formatPredictiveTime,
  formatSyncTime,
} = require('./presentation');

test('muestra solo lecturas físicas válidas, conserva unidades y excluye sensores fallidos', () => {
  const readings = latestReadings([
    { magnitud: 'nivel_cm', valor: 94.5, calidad: 'valida', capturado_en: '2026-10-09T12:00:00Z' },
    { magnitud: 'nivel_cm', valor: 98.5, calidad: 'valida', capturado_en: '2026-10-09T11:00:00Z' },
    { magnitud: 'ph', valor: 6.3, calidad: 'invalida', capturado_en: '2026-10-09T12:10:00Z' },
    { magnitud: 'valor_desconocido', valor: 42, calidad: 'valida', capturado_en: '2026-10-09T12:30:00Z' },
  ]);

  assert.equal(readings.length, 1);
  assert.equal(readings[0].valor, 94.5);
  const [metric] = buildDashboardMetrics({ deviceSummary: { datos: readings } });
  assert.equal(metric.label, 'Nivel');
  assert.equal(metric.unit, 'cm');
  assert.equal(metric.source, 'Medición real');
  assert.equal(metric.value, '94.5');
  assert.ok(formatMeasurementTime(metric.capturedAt).includes('hora de Lima'));
});

test('un período sin lecturas ni predicciones no inventa métricas ni porcentajes', () => {
  assert.deepEqual(buildDashboardMetrics({ deviceSummary: { datos: [] }, overview: { predicciones: [] } }), []);
});

test('la tarjeta selecciona el punto temporal del horizonte y conserva el límite orientativo', () => {
  const forecast = {
    variable: 'consumo_l',
    modelo: 'baseline-horario-v1',
    intervalo_metodo: 'banda_heuristica_no_calibrada',
    historial: Array.from({ length: 8 }, (_, index) => ({
      fecha: `2026-10-09T${String(index).padStart(2, '0')}:00:00Z`, valor: index + 1,
    })),
    serie: [
      { estimado: 2, limite_inferior: 1, limite_superior: 3, fecha_estimada: '2026-10-10T01:00:00Z' },
      { estimado: 4, limite_inferior: 2, limite_superior: 6, fecha_estimada: '2026-10-10T02:00:00Z' },
    ],
  };
  const [metric] = buildDashboardMetrics({ overview: { predicciones: [forecast] } }, 2);

  assert.equal(metric.label, 'Consumo por hora previsto a 2 h');
  assert.equal(metric.value, '4');
  assert.equal(metric.unit, 'L/h');
  assert.equal(metric.kind, 'forecast');
  assert.equal(metric.horizon, 2);
  assert.equal(metric.source, 'Pronóstico con datos reales');
  assert.equal(metric.dataCutoffAt, '2026-10-09T07:00:00Z');
  assert.equal(metric.forecastAt, '2026-10-10T02:00:00Z');
  assert.equal(metric.capturedAt, undefined, 'a future forecast point is not labeled as a captured measurement');
  assert.equal(metric.observedSeries.length, 6, 'long history is sampled without altering its endpoints');
  assert.equal(metric.forecastSeries.length, 2);
  assert.deepEqual(metric.uncertainty, ['2', '6']);
  assert.equal(metric.intervalMethod, 'banda_heuristica_no_calibrada');
  assert.ok(formatPredictiveTime(metric.forecastAt).includes('hora de Lima'));
});

test('expone el filtro de promoción online y deja claro que no valida campo', () => {
  const forecast = {
    variable: 'consumo_l', modelo: 'promedio_horario',
    metricas: { promocion_candidato: 'baseline_conservado', mejora_relativa_mae_candidato: 0.04,
      sesgo_relativo_candidato: 0.02 },
    serie: [{ estimado: 4, limite_inferior: 2, limite_superior: 6, fecha_estimada: '2026-10-10T02:00:00Z' }],
  };
  const [metric] = buildDashboardMetrics({ overview: { predicciones: [forecast] } }, 1);
  assert.equal(metric.promotionStatus, 'Se conserva el baseline: la tendencia no superó todos los criterios.');
  assert.equal(metric.candidateMaeImprovementPct, '4');
  assert.equal(metric.candidateRelativeBiasPct, '2');
});

test('un incidente operativo se distingue de un pronóstico', () => {
  const incident = formatIncident({
    id: 17,
    tipo: 'flujo_continuo',
    nivel: 'critical',
    mensaje: 'Revisar caudal sostenido.',
    estado: 'reconocida',
    origen: 'real',
    creada_en: '2026-10-09T12:00:00Z',
  });

  assert.equal(incident.id, '17');
  assert.equal(incident.title, 'Revisar caudal sostenido.');
  assert.equal(incident.severity, 'Crítica');
  assert.equal(incident.state, 'Reconocida');
  assert.equal(incident.origin, 'real');
});

test('riesgos sin calibrar no se presentan como porcentajes de acierto', () => {
  const risk = formatPredictiveRisk({
    tipo_alerta: 'nivel_bajo',
    severidad: 'high',
    probabilidad: 0.85,
    probabilidad_metodo: 'heuristica_no_calibrada',
    ventana_horas: 24,
    mensaje: 'Revisar nivel estimado.',
  });

  assert.equal(risk.probability, 'Probabilidad no disponible: falta calibración');
  assert.equal(risk.horizon, 24);
  const calibrated = formatPredictiveRisk({
    tipo_alerta: 'nivel_bajo', severidad: 'high', probabilidad: 0.8,
    probabilidad_metodo: 'calibrada', ventana_horas: 24,
  });
  assert.equal(calibrated.probability, 'Probabilidad calibrada: 80%');
  assert.ok(formatSyncTime('2026-10-09T12:00:00Z').includes('hora de Lima'));
});
