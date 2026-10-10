'use strict';

const CACHE_VERSION = 1;
const DEFAULT_MAX_AGE_MS = 24 * 60 * 60 * 1000;
const MAX_CACHE_BYTES = 4096;
const MAX_INDEX_ENTRIES = 20;

function isOfflineFailure(error) {
  return error?.status === 0 && ['SIN_CONEXION', 'TIEMPO_AGOTADO'].includes(error?.code);
}

function safeId(value) {
  const id = String(value ?? '');
  return /^[A-Za-z0-9._-]{1,80}$/.test(id) ? id : null;
}

function compactPoint(point, forecast = false) {
  if (!point || typeof point !== 'object') return null;
  const time = forecast ? point.fecha_estimada : point.fecha;
  const value = forecast ? point.estimado : point.valor;
  if (!time || !Number.isFinite(Number(value))) return null;
  const result = forecast ? { fecha_estimada: time, estimado: Number(value) }
    : { fecha: time, valor: Number(value) };
  if (forecast && point.limite_inferior != null && Number.isFinite(Number(point.limite_inferior))) result.limite_inferior = Number(point.limite_inferior);
  if (forecast && point.limite_superior != null && Number.isFinite(Number(point.limite_superior))) result.limite_superior = Number(point.limite_superior);
  return result;
}

function compactDashboard(dashboard, installation, savedAt) {
  const overview = dashboard?.overview || {};
  const sourcePrediction = (overview.predicciones || []).find((item) => item.variable === 'consumo_l');
  let prediction = null;
  if (sourcePrediction) {
    const series = sourcePrediction.serie || [];
    const horizons = [6, 12, 24].map((hour) => ({ point: series[hour - 1], horizon: hour })).filter(({ point }) => point);
    const selected = new Map(horizons.map(({ point, horizon }) => [point.fecha_estimada, { point, horizon }]));
    const forecastSeries = [...selected.values()].map(({ point, horizon }) => ({
      ...compactPoint(point, true), horizonte: horizon,
    })).filter((point) => point.fecha_estimada);
    const history = (sourcePrediction.historial || []).map((point) => compactPoint(point)).filter(Boolean);
    const historySample = history.length <= 6 ? history : Array.from({ length: 6 }, (_, i) => history[Math.round(i * (history.length - 1) / 5)]);
    const maxHorizon = series[23] ? 24 : series[11] ? 12 : series[5] ? 6 : series.length;
    const last = series[Math.max(0, maxHorizon - 1)] || sourcePrediction;
    prediction = {
      variable: 'consumo_l', horizonte: maxHorizon,
      estimado: Number(last.estimado), fecha_estimada: last.fecha_estimada,
      limite_inferior: Number.isFinite(Number(last.limite_inferior)) ? Number(last.limite_inferior) : null,
      limite_superior: Number.isFinite(Number(last.limite_superior)) ? Number(last.limite_superior) : null,
      intervalo_metodo: sourcePrediction.intervalo_metodo,
      modelo: sourcePrediction.modelo,
      metricas: sourcePrediction.metricas ? {
        mae: sourcePrediction.metricas.mae,
        mae_baseline: sourcePrediction.metricas.mae_baseline,
        promocion_candidato: sourcePrediction.metricas.promocion_candidato,
        mejora_relativa_mae_candidato: sourcePrediction.metricas.mejora_relativa_mae_candidato,
        sesgo_relativo_candidato: sourcePrediction.metricas.sesgo_relativo_candidato,
      } : undefined,
      historial: historySample,
      serie: forecastSeries,
    };
  }
  const readings = (dashboard?.deviceSummary?.datos || []).filter((row) => row && row.calidad === 'valida')
    .filter((row) => row.valor != null && Number.isFinite(Number(row.valor)))
    .slice(0, 5).map((row) => ({
      magnitud: row.magnitud, valor: Number(row.valor), calidad: row.calidad,
      capturado_en: row.capturado_en, unidad: row.unidad,
    }));
  const alerts = (overview.alertas || []).slice(0, 3).map((row) => ({
    tipo_alerta: row.tipo_alerta, punto_id: row.punto_id,
    ventana_horas: row.ventana_horas, mensaje: String(row.mensaje || '').slice(0, 100),
    severidad: row.severidad, probabilidad_metodo: row.probabilidad_metodo,
    probabilidad: row.probabilidad, fecha_estimada: row.fecha_estimada,
  }));
  const incidents = (dashboard?.incidents || []).slice(0, 3).map((row) => ({
    id: String(row.id ?? '').slice(0, 32), mensaje: String(row.mensaje || '').slice(0, 100),
    nivel: row.nivel, severidad: row.severidad, estado: row.estado,
    tipo: row.tipo, creada_en: row.creada_en, origen: row.origen,
  }));
  return {
    overview: { origen: overview.origen, estado: overview.estado, alertas: alerts,
      predicciones: prediction ? [prediction] : [] },
    deviceSummary: { datos: readings },
    incidents,
    installation: {
      id: String(installation.id), organizacion_id: String(installation.organizacion_id),
      nombre: String(installation.nombre || '').slice(0, 80),
      organizacion_nombre: String(installation.organizacion_nombre || '').slice(0, 80),
      zona_horaria: installation.zona_horaria,
    },
    fetchedAt: savedAt,
    offline: true,
  };
}

function createDashboardCache({ secureStore, now = () => Date.now(), maxAgeMs = DEFAULT_MAX_AGE_MS, maxBytes = MAX_CACHE_BYTES }) {
  if (!secureStore?.getItemAsync || !secureStore?.setItemAsync || !secureStore?.deleteItemAsync) {
    throw new TypeError('La caché offline requiere almacenamiento seguro configurado.');
  }
  const indexKey = (user) => `yaku-dash-index-v${CACHE_VERSION}-${user}`;
  const dataKey = (user, organization, installation) => `yaku-dash-v${CACHE_VERSION}-${user}-${organization}-${installation}`;

  async function indexFor(user) {
    const raw = await secureStore.getItemAsync(indexKey(user));
    if (!raw) return [];
    try {
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed.filter((item) => safeId(item.organizationId) && safeId(item.installationId)) : [];
    } catch {
      await secureStore.deleteItemAsync(indexKey(user));
      return [];
    }
  }

  async function save(userId, dashboard) {
    const user = safeId(userId);
    const organization = safeId(dashboard?.installation?.organizacion_id);
    const installation = safeId(dashboard?.installation?.id);
    if (!user || !organization || !installation) return false;
    const savedAt = new Date(now()).toISOString();
    const compact = compactDashboard(dashboard, dashboard.installation, savedAt);
    const serialized = JSON.stringify({ version: CACHE_VERSION, savedAt, dashboard: compact });
    const byteLength = encodeURIComponent(serialized).replace(/%[A-F\d]{2}/g, 'U').length;
    if (byteLength > maxBytes) return false;
    const key = dataKey(user, organization, installation);
    const previous = await indexFor(user);
    const next = [{ organizationId: organization, installationId: installation, savedAt },
      ...previous.filter((item) => item.organizationId !== organization || item.installationId !== installation)]
      .slice(0, MAX_INDEX_ENTRIES);
    await secureStore.setItemAsync(indexKey(user), JSON.stringify(next));
    await secureStore.setItemAsync(key, serialized);
    for (const removed of previous.slice(MAX_INDEX_ENTRIES - 1)) {
      await secureStore.deleteItemAsync(dataKey(user, removed.organizationId, removed.installationId));
    }
    return true;
  }

  async function get(userId, organizationId, installationId) {
    const user = safeId(userId);
    const organization = safeId(organizationId);
    const installation = safeId(installationId);
    if (!user || !organization || !installation) return null;
    const key = dataKey(user, organization, installation);
    const raw = await secureStore.getItemAsync(key);
    if (!raw) return null;
    let record;
    try { record = JSON.parse(raw); } catch {
      await secureStore.deleteItemAsync(key);
      return null;
    }
    const savedAt = Date.parse(record?.savedAt || '');
    if (record?.version !== CACHE_VERSION || !Number.isFinite(savedAt) || now() - savedAt < 0 || now() - savedAt > maxAgeMs) {
      await secureStore.deleteItemAsync(key);
      return null;
    }
    return record.dashboard;
  }

  async function getLatest(userId) {
    const user = safeId(userId);
    if (!user) return null;
    const entries = await indexFor(user);
    for (const item of entries) {
      const snapshot = await get(user, item.organizationId, item.installationId);
      if (snapshot) return snapshot;
    }
    return null;
  }

  async function clearUser(userId) {
    const user = safeId(userId);
    if (!user) return;
    const entries = await indexFor(user);
    await Promise.all(entries.map((item) => secureStore.deleteItemAsync(
      dataKey(user, item.organizationId, item.installationId),
    )));
    await secureStore.deleteItemAsync(indexKey(user));
  }

  return { save, get, getLatest, clearUser };
}

module.exports = { CACHE_VERSION, DEFAULT_MAX_AGE_MS, MAX_CACHE_BYTES, compactDashboard, createDashboardCache, isOfflineFailure };
