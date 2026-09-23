const DEMO_DATA_URL = 'http://127.0.0.1:8080/data/demo.json';

const fallbackDemoSession = {
  accessToken: 'demo-access-token',
  refreshToken: 'demo-refresh-token',
  tokenType: 'Bearer',
  expiresIn: 900,
  usuario: {
    id: 'demo-user',
    nombre: 'Usuario demo',
    email: 'usuario@demo.local',
    email_verificado: true,
    activo: true,
  },
};

const fallbackDemoMetrics = [
  { label: 'Nivel', value: '68%', suffix: '', trend: '+2.0%' },
  { label: 'Consumo', value: '12.4', suffix: 'L/min', trend: '+5.0%' },
  { label: 'Presión', value: '2.8', suffix: 'bar', trend: '-3.0%' },
  { label: 'Alertas', value: '3', suffix: 'act.', trend: '2 crit.' },
];

const fallbackDemoAlerts = [
  { id: 'A-101', title: 'Presión baja', severity: 'alta', description: 'La presión del sistema está por debajo del rango operativo.', time: 'Hace 12 min', status: 'Activa' },
  { id: 'A-102', title: 'Consumo nocturno', severity: 'media', description: 'Se observa un consumo por encima del patrón habitual.', time: 'Hace 1 h', status: 'Revisar' },
  { id: 'A-103', title: 'Nivel bajo', severity: 'baja', description: 'El nivel del reservorio está en el umbral de aviso.', time: 'Hace 2 h', status: 'Activa' },
];

function normalizeSeverity(level) {
  const mapped = {
    critical: 'alta',
    critico: 'alta',
    high: 'alta',
    medium: 'media',
    low: 'baja',
    baja: 'baja',
    media: 'media',
  };

  return mapped[String(level || '').toLowerCase()] || 'media';
}

function buildDemoMetrics(run = {}) {
  const pattern = Array.isArray(run.patrones) && run.patrones[0] ? run.patrones[0] : {};
  const alerts = Array.isArray(run.alertas) ? run.alertas : [];
  const consumoReal = Number(pattern.consumo_real ?? 12.4);
  const consumoEsperado = Number(pattern.consumo_esperado ?? 10.4);
  const ratio = Math.min(100, Math.max(0, Math.round((consumoReal / Math.max(consumoEsperado, 1)) * 100)));

  return [
    { label: 'Nivel', value: `${ratio}%`, suffix: '', trend: '+2.0%' },
    { label: 'Consumo', value: consumoReal.toFixed(1), suffix: 'L/min', trend: `${((consumoReal - consumoEsperado) / Math.max(consumoEsperado, 1) * 100).toFixed(1)}%` },
    { label: 'Presión', value: '2.8', suffix: 'bar', trend: '-3.0%' },
    { label: 'Alertas', value: `${Math.max(1, alerts.length)}`, suffix: 'act.', trend: `${alerts.filter((alert) => ['critical', 'critico', 'high'].includes(String(alert.severidad || '').toLowerCase())).length} crit.` },
  ];
}

function buildDemoAlerts(alerts = []) {
  const list = alerts.length ? alerts : fallbackDemoAlerts;
  return list.map((alert) => ({
    id: alert.id || 'demo-alert',
    title: alert.mensaje || alert.title || 'Alerta predictiva',
    severity: normalizeSeverity(alert.severidad || alert.severity || 'medium'),
    description: alert.mensaje || alert.description || 'Se observa una variación fuera del patrón habitual.',
    time: formatRelativeTime(alert.fecha_estimada || alert.time),
    status: alert.estado === 'resuelta' ? 'Resuelta' : alert.estado === 'ignorada' ? 'Ignorada' : 'Activa',
  }));
}

function formatRelativeTime(value) {
  if (!value) return 'Hace un momento';

  const diffMs = Date.now() - new Date(value).getTime();
  const totalMinutes = Math.max(1, Math.round(diffMs / 60000));

  if (totalMinutes < 60) return `Hace ${totalMinutes} min`;
  const hours = Math.round(totalMinutes / 60);
  if (hours < 24) return `Hace ${hours} h`;
  const days = Math.round(hours / 24);
  return `Hace ${days} d`;
}

async function loadDemoSnapshot() {
  try {
    const response = await fetch(DEMO_DATA_URL, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const data = await response.json();
    const selectedRun = data.runs && (data.runs['24'] || data.runs['12'] || data.runs['6'] || Object.values(data.runs)[0]);
    const run = selectedRun || {};

    return {
      session: { ...fallbackDemoSession },
      metrics: buildDemoMetrics(run),
      alerts: buildDemoAlerts(run.alertas || []),
      notice: data.notice || 'Datos sintéticos de prueba.',
      source: 'web/data/demo.json',
      asOf: data.as_of || null,
    };
  } catch (error) {
    return {
      session: { ...fallbackDemoSession },
      metrics: fallbackDemoMetrics,
      alerts: fallbackDemoAlerts,
      notice: 'No se pudo leer la demo de la web; se conserva el escenario local.',
      source: 'fallback-local',
      asOf: null,
    };
  }
}

module.exports = {
  DEMO_DATA_URL,
  fallbackDemoSession,
  fallbackDemoMetrics,
  fallbackDemoAlerts,
  buildDemoMetrics,
  buildDemoAlerts,
  loadDemoSnapshot,
};
