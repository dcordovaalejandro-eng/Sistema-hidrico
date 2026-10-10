'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createDashboardCache, DEFAULT_MAX_AGE_MS, MAX_CACHE_BYTES, isOfflineFailure } = require('./dashboardCache');
const { buildDashboardMetrics } = require('./presentation');

function adapter(options = {}) {
  const data = new Map();
  let now = options.now || Date.parse('2026-10-10T12:00:00Z');
  const secureStore = {
    async getItemAsync(key) { return data.get(key) || null; },
    async setItemAsync(key, value) { data.set(key, value); },
    async deleteItemAsync(key) { data.delete(key); },
  };
  return { cache: createDashboardCache({ secureStore, now: () => now, ...options }), data, advance(ms) { now += ms; } };
}

function dashboard(organization = '10', site = '20') {
  const origin = Date.parse('2026-10-10T00:00:00Z');
  return {
    overview: {
      origen: 'real', estado: 'disponible',
      predicciones: [{ variable: 'consumo_l', modelo: 'baseline', intervalo_metodo: 'heuristico',
        serie: Array.from({ length: 24 }, (_, index) => ({
          fecha_estimada: new Date(origin + (index + 1) * 3600000).toISOString(),
          estimado: 10 + index, limite_inferior: 8 + index, limite_superior: 12 + index,
        })),
        historial: Array.from({ length: 24 }, (_, index) => ({
          fecha: new Date(origin - (23 - index) * 3600000).toISOString(), valor: index,
        })),
        metricas: { mae: 2, mae_baseline: 3, promocion_candidato: 'baseline_conservado' },
      }],
      alertas: [{ tipo_alerta: 'consumo', punto_id: '1', ventana_horas: 6, mensaje: 'Riesgo observado', severidad: 'media' }],
    },
    deviceSummary: { datos: [{ magnitud: 'nivel_cm', valor: 20, calidad: 'valida', capturado_en: '2026-10-10T11:55:00Z' }] },
    incidents: [{ id: '31', mensaje: 'Incidente abierto', nivel: 'high', estado: 'abierta', tipo: 'caudal', creada_en: '2026-10-10T11:00:00Z' }],
    installation: { id: site, organizacion_id: organization, nombre: 'Casa', organizacion_nombre: 'Hogar' },
    fetchedAt: '2026-10-10T12:00:00.000Z',
  };
}

test('cacha una vista compacta y segura por usuario, organizacion e instalacion', async () => {
  const { cache, data } = adapter();
  assert.equal(await cache.save('7', dashboard()), true);
  const restored = await cache.get('7', '10', '20');
  assert.equal(restored.offline, true);
  assert.equal(restored.installation.id, '20');
  assert.equal(restored.overview.origen, 'real');
  assert.equal(restored.overview.predicciones[0].serie.length, 3);
  assert.deepEqual(restored.overview.predicciones[0].serie.map((point) => point.horizonte), [6, 12, 24]);
  assert.equal(restored.overview.predicciones[0].historial.length, 6);
  assert.deepEqual([6, 12, 24].map((horizon) => buildDashboardMetrics(restored, horizon)[1].value), ['15', '21', '33']);
  assert.equal([...data.values()].some((value) => value.includes('access_token')), false);
});

test('no mezcla cuentas o instalaciones y limita antiguedad a 24 horas', async () => {
  const { cache, advance } = adapter();
  await cache.save('7', dashboard());
  assert.equal(await cache.get('8', '10', '20'), null);
  assert.equal(await cache.get('7', '10', '21'), null);
  advance(DEFAULT_MAX_AGE_MS + 1);
  assert.equal(await cache.get('7', '10', '20'), null);
});

test('retiene el resumen compacto habitual dentro del limite seguro', async () => {
  const { cache, data } = adapter();
  const snapshot = dashboard();
  snapshot.deviceSummary.datos = Array.from({ length: 5 }, (_, index) => ({
    magnitud: ['nivel_cm', 'caudal_lmin', 'presion_kpa', 'ph', 'turbidez_ntu'][index],
    valor: index + 1, calidad: 'valida', capturado_en: '2026-10-10T11:55:00Z', unidad: 'u',
  }));
  snapshot.overview.alertas = Array.from({ length: 3 }, (_, index) => ({
    tipo_alerta: 'nivel_bajo', punto_id: String(index + 1), ventana_horas: 6,
    mensaje: 'Descenso sostenido que requiere verificacion operativa.', severidad: 'alta',
  }));
  snapshot.incidents = Array.from({ length: 3 }, (_, index) => ({
    id: String(index + 1), mensaje: 'Incidente operativo de caudal en verificacion.',
    nivel: 'high', estado: 'abierta', tipo: 'caudal', creada_en: '2026-10-10T11:00:00Z',
  }));
  assert.equal(await cache.save('7', snapshot), true);
  const record = [...data.entries()].find(([key]) => key.startsWith('yaku-dash-v1-'))[1];
  assert.ok(Buffer.byteLength(record) <= MAX_CACHE_BYTES);
});

test('permite recuperar la ultima sede del mismo usuario sin conocer su selector', async () => {
  const { cache } = adapter();
  await cache.save('7', dashboard('11', '21'));
  const restored = await cache.getLatest('7');
  assert.equal(restored.installation.organizacion_id, '11');
  assert.equal(await cache.getLatest('8'), null);
});

test('no persiste una cache demasiado grande ni identificadores invalidos', async () => {
  const { cache, data } = adapter({ maxBytes: 80 });
  assert.equal(await cache.save('7', dashboard()), false);
  assert.equal(data.size, 0);
  assert.equal(await cache.save('../7', dashboard()), false);
});

test('cierra la particion offline al cerrar o cambiar de cuenta', async () => {
  const { cache } = adapter();
  await cache.save('7', dashboard());
  await cache.save('7', dashboard('10', '21'));
  await cache.clearUser('7');
  assert.equal(await cache.getLatest('7'), null);
});

test('solo permite fallback offline ante errores de conectividad y timeout', () => {
  assert.equal(isOfflineFailure({ status: 0, code: 'SIN_CONEXION' }), true);
  assert.equal(isOfflineFailure({ status: 0, code: 'TIEMPO_AGOTADO' }), true);
  assert.equal(isOfflineFailure({ status: 401, code: 'SESION_VENCIDA' }), false);
  assert.equal(isOfflineFailure({ status: 403, code: 'PERMISO_DENEGADO' }), false);
  assert.equal(isOfflineFailure({ status: 503, code: 'SERVICIO_NO_DISPONIBLE' }), false);
});
