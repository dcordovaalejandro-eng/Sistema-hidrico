const SENSOR_FIELDS = {
  nivel_cm: { label: 'Nivel', unit: 'cm' },
  caudal_lmin: { label: 'Caudal', unit: 'L/min' },
  presion_kpa: { label: 'Presión', unit: 'kPa' },
  ph: { label: 'pH', unit: '' },
  turbidez_ntu: { label: 'Turbidez', unit: 'NTU' },
  contador_l: { label: 'Volumen registrado', unit: 'L' },
};

const SEVERITY_LABELS = {
  critical: 'Crítica',
  high: 'Alta',
  medium: 'Media',
  low: 'Baja',
  critica: 'Crítica',
  alta: 'Alta',
  media: 'Media',
  baja: 'Baja',
};

const INCIDENT_STATES = {
  abierta: 'Abierta',
  reconocida: 'Reconocida',
  resuelta: 'Resuelta',
  descartada: 'Descartada',
};

function formatNumber(value, digits = 2) {
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  return new Intl.NumberFormat('es-PE', { maximumFractionDigits: digits }).format(number);
}

function sampleSeries(points = [], limit = 6) {
  const valid = points.filter((point) => point && Number.isFinite(Number(point.value)));
  if (valid.length <= limit) return valid;
  return Array.from({ length: limit }, (_, index) => (
    valid[Math.round(index * (valid.length - 1) / (limit - 1))]
  ));
}

function latestReadings(readings = []) {
  const byMagnitude = new Map();
  for (const reading of readings) {
    if (!reading || reading.calidad !== 'valida' || reading.valor == null) continue;
    if (!SENSOR_FIELDS[reading.magnitud] || !Number.isFinite(Number(reading.valor))) continue;

    const previous = byMagnitude.get(reading.magnitud);
    if (!previous || String(reading.capturado_en || '') > String(previous.capturado_en || '')) {
      byMagnitude.set(reading.magnitud, reading);
    }
  }
  return [...byMagnitude.values()].sort((left, right) => (
    String(right.capturado_en || '').localeCompare(String(left.capturado_en || ''))
  ));
}

function buildDashboardMetrics(dashboard, horizon = 24) {
  const readings = latestReadings(dashboard?.deviceSummary?.datos);
  const metrics = readings.slice(0, 3).map((reading) => {
    const field = SENSOR_FIELDS[reading.magnitud];
    return {
      kind: 'measurement',
      label: field.label,
      value: formatNumber(reading.valor),
      unit: field.unit,
      capturedAt: reading.capturado_en || null,
      source: 'Medición real',
    };
  });

  const prediction = (dashboard?.overview?.predicciones || []).find((item) => (
    item.variable === 'consumo_l'
  ));
  const horizonPoint = prediction?.serie?.find((point) => Number(point.horizonte) === Number(horizon))
    || prediction?.serie?.[horizon - 1] || prediction;
  const predictedLiters = formatNumber(horizonPoint?.estimado);

  if (predictedLiters !== null) {
    const history = Array.isArray(prediction?.historial) ? prediction.historial : [];
    const forecast = Array.isArray(prediction?.serie) ? prediction.serie : [];
    const origin = dashboard?.overview?.origen === 'simulado' ? 'simulado' : 'real';
    metrics.push({
      kind: 'forecast',
      label: `Consumo por hora previsto a ${horizon} h`,
      horizon,
      value: predictedLiters,
      unit: 'L/h',
      forecastAt: horizonPoint?.fecha_estimada || prediction?.fecha_estimada || null,
      dataCutoffAt: history.length ? history[history.length - 1]?.fecha || null : null,
      source: origin === 'simulado' ? 'Pronóstico con datos simulados' : 'Pronóstico con datos reales',
      observedSeries: sampleSeries(history.map((point) => ({
        at: point.fecha,
        value: Number(point.valor),
        lower: null,
        upper: null,
      }))),
      forecastSeries: forecast.map((point) => ({
        at: point.fecha_estimada,
        value: Number(point.estimado),
        lower: Number(point.limite_inferior),
        upper: Number(point.limite_superior),
      })).filter((point) => Number.isFinite(point.value)),
      uncertainty: [
        formatNumber(horizonPoint?.limite_inferior),
        formatNumber(horizonPoint?.limite_superior),
      ],
      intervalMethod: prediction.intervalo_metodo || 'no disponible',
      model: prediction.modelo || 'no disponible',
      evaluationMae: formatNumber(prediction.metricas?.mae, 3),
      baselineMae: formatNumber(prediction.metricas?.mae_baseline, 3),
      promotionStatus: prediction.metricas?.promocion_candidato === 'aceptada_por_filtro_online'
        ? 'Tendencia supera el filtro online; no equivale a validación de campo.'
        : prediction.metricas?.promocion_candidato === 'baseline_conservado'
          ? 'Se conserva el baseline: la tendencia no superó todos los criterios.' : null,
      candidateMaeImprovementPct: formatNumber(
        Number.isFinite(prediction.metricas?.mejora_relativa_mae_candidato)
          ? prediction.metricas.mejora_relativa_mae_candidato * 100 : null, 1),
      candidateRelativeBiasPct: formatNumber(
        Number.isFinite(prediction.metricas?.sesgo_relativo_candidato)
          ? prediction.metricas.sesgo_relativo_candidato * 100 : null, 1),
    });
  }

  return metrics;
}

function formatIncident(incident) {
  const rawSeverity = String(incident?.nivel || incident?.severidad || 'medium').toLowerCase();
  const rawState = String(incident?.estado || '').toLowerCase();
  const createdAt = incident?.creada_en || null;

  return {
    id: String(incident?.id ?? ''),
    title: incident?.mensaje || 'Incidente operativo',
    severity: SEVERITY_LABELS[rawSeverity] || 'Sin clasificar',
    state: INCIDENT_STATES[rawState] || 'Estado desconocido',
    type: incident?.tipo || 'Incidente',
    createdAt,
    origin: incident?.origen || null,
  };
}

function formatPredictiveRisk(risk) {
  const calibrated = risk?.probabilidad_metodo === 'calibrada'
    && Number.isFinite(risk?.probabilidad) && risk.probabilidad >= 0 && risk.probabilidad <= 1;
  return {
    id: `${risk?.tipo_alerta || 'riesgo'}:${risk?.punto_id || ''}:${risk?.ventana_horas || ''}`,
    title: risk?.mensaje || 'Riesgo estimado',
    severity: SEVERITY_LABELS[String(risk?.severidad || '').toLowerCase()] || 'Sin clasificar',
    probability: calibrated ? `Probabilidad calibrada: ${(risk.probabilidad * 100).toFixed(0)}%`
      : 'Probabilidad no disponible: falta calibración',
    horizon: Number(risk?.ventana_horas) || null,
    estimatedAt: risk?.fecha_estimada || null,
  };
}

function formatMeasurementTime(value) {
  if (!value) return 'La medición no incluye hora de captura';
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return 'La hora de captura no está disponible';
  return `Medición capturada: ${new Intl.DateTimeFormat('es-PE', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'America/Lima',
  }).format(date)} (hora de Lima)`;
}

function formatPredictiveTime(value) {
  if (!value) return 'Hora del pronóstico no disponible';
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return 'Hora del pronóstico no disponible';
  return `${new Intl.DateTimeFormat('es-PE', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'America/Lima',
  }).format(date)} (hora de Lima)`;
}

function formatSyncTime(value, offline = false) {
  if (!value) return 'Hora de sincronización no disponible';
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return 'Hora de sincronización no disponible';
  return `${offline ? 'Última sincronización' : 'Consulta a la API'}: ${new Intl.DateTimeFormat('es-PE', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'America/Lima',
  }).format(date)} (hora de Lima)`;
}

module.exports = {
  SENSOR_FIELDS,
  latestReadings,
  buildDashboardMetrics,
  formatIncident,
  formatPredictiveRisk,
  formatMeasurementTime,
  formatPredictiveTime,
  formatSyncTime,
};
