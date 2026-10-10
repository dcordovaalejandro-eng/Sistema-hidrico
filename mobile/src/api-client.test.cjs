const test = require('node:test');
const assert = require('node:assert/strict');

const { createApiClient } = require('./apiClient');

function makeSession(overrides = {}) {
  return {
    access_token: 'access-old',
    token_type: 'Bearer',
    refresh_token: 'refresh-old-123456789012345678901234567890',
    usuario: { id: '17', email: 'user@example.test' },
    ...overrides,
  };
}

function makeResponse(status, payload = null) {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: async () => payload,
  };
}

function makeStorage(initialSession = null) {
  return {
    value: initialSession,
    clears: 0,
    saves: [],
    async loadSession() { return this.value; },
    async saveSession(session) {
      this.value = session;
      this.saves.push(session);
    },
    async clearSession() {
      this.clears += 1;
      this.value = null;
    },
  };
}

test('enumera únicamente recursos que entrega la API y conserva el alcance de su organización', async () => {
  const calls = [];
  const storage = makeStorage(makeSession());
  const api = createApiClient({
    baseUrl: 'https://api.example.test/',
    storage,
    fetchImpl: async (url, options) => {
      calls.push({ url: String(url), options });
      if (String(url).includes('/api/v1/organizaciones?')) {
        return makeResponse(200, {
          datos: [{ id: '88', nombre: 'Cuenta autorizada' }],
          siguiente_cursor: null,
        });
      }
      if (String(url).includes('/organizaciones/88/instalaciones?')) {
        return makeResponse(200, {
          datos: [{ id: '41', nombre: 'Sede autorizada' }],
          siguiente_cursor: null,
        });
      }
      return makeResponse(403, { mensaje: 'Recurso no disponible.' });
    },
  });

  const installations = await api.fetchAccessibleInstallations(storage.value);
  assert.deepEqual(installations.map(({ id, organizacion_id, organizacion_nombre }) => ({ id, organizacion_id, organizacion_nombre })), [
    { id: '41', organizacion_id: '88', organizacion_nombre: 'Cuenta autorizada' },
  ]);
  assert.equal(calls.length, 2);
  assert.ok(calls.every(({ options }) => options.headers.Authorization === 'Bearer access-old'));
  assert.match(calls[1].url, /\/organizaciones\/88\/instalaciones\?/);
});

test('filtra el overview y las mediciones por instalación autorizada y origen real', async () => {
  const calls = [];
  const session = makeSession();
  const api = createApiClient({
    baseUrl: 'https://api.example.test',
    storage: makeStorage(session),
    fetchImpl: async (url, options) => {
      calls.push({ url: String(url), options });
      const path = String(url);
      if (path.includes('/analytics/overview?')) return makeResponse(200, { origen: 'real', predicciones: [] });
      if (path.includes('/resumen?origen=real')) return makeResponse(200, { origen: 'real', datos: [] });
      if (path.includes('/analytics/incidents?')) return makeResponse(200, { datos: [] });
      return makeResponse(403, { mensaje: 'Recurso no disponible.' });
    },
  });

  await api.fetchDashboardData(session, { id: '41', organizacion_id: '88' }, 6);
  assert.equal(calls.length, 3);
  assert.ok(calls.every(({ options }) => options.headers.Authorization === 'Bearer access-old'));
  assert.ok(calls.some(({ url }) => url.includes('origen=real')));
  assert.ok(calls.some(({ url }) => url.includes('horizonte=6')));
  assert.ok(calls.every(({ url }) => !url.includes('origen=simulado')));
});

test('envía el payload de activación únicamente a la instalación seleccionada y autorizada', async () => {
  const calls = [];
  const session = makeSession();
  const activation = { uid: 'HS-01', codigo_activacion: 'activation-secret-with-at-least-32-characters' };
  const api = createApiClient({
    baseUrl: 'https://api.example.test',
    storage: makeStorage(session),
    fetchImpl: async (url, options) => {
      calls.push({ url: String(url), options });
      return makeResponse(201, { id: '9', uid: activation.uid, estado: 'alta' });
    },
  });

  await api.linkHidroSense(session, { id: '41', organizacion_id: '88' }, activation);
  assert.equal(calls.length, 1);
  assert.match(calls[0].url, /\/api\/v1\/organizaciones\/88\/instalaciones\/41\/vinculaciones$/);
  assert.equal(calls[0].options.method, 'POST');
  assert.equal(calls[0].options.headers.Authorization, 'Bearer access-old');
  assert.deepEqual(JSON.parse(calls[0].options.body), activation);
});

test('no envía un código de activación sin instalación autorizada', async () => {
  const storage = makeStorage(makeSession());
  let requests = 0;
  const api = createApiClient({
    baseUrl: 'https://api.example.test', storage,
    fetchImpl: async () => { requests += 1; return makeResponse(403); },
  });
  assert.throws(() => api.linkHidroSense(storage.value, null, { uid: 'HS-01', codigo_activacion: 'x'.repeat(40) }),
    (error) => error.code === 'INSTALACION_REQUERIDA');
  assert.equal(requests, 0);
});

test('las solicitudes simultáneas renuevan el refresh token una sola vez y reintentan con el token nuevo', async () => {
  const saved = makeSession();
  const storage = makeStorage(saved);
  const seenAuthorization = [];
  let refreshCount = 0;
  let freshResponseCount = 0;
  const renewed = makeSession({ access_token: 'access-new', refresh_token: 'refresh-new-123456789012345678901234567890' });

  const api = createApiClient({
    baseUrl: 'https://api.example.test',
    storage,
    fetchImpl: async (url, options) => {
      const path = String(url);
      if (path.endsWith('/auth/android/refresh')) {
        refreshCount += 1;
        assert.equal(JSON.parse(options.body).refresh_token, 'refresh-old-123456789012345678901234567890');
        return makeResponse(200, renewed);
      }
      if (path.endsWith('/auth/android/login')) return makeResponse(404);

      seenAuthorization.push(options.headers.Authorization);
      if (options.headers.Authorization === 'Bearer access-old') return makeResponse(401, { codigo: 'SESION_INVALIDA' });
      freshResponseCount += 1;
      if (path.includes('/analytics/overview?')) return makeResponse(200, { predicciones: [] });
      if (path.includes('/resumen?origen=real')) return makeResponse(200, { datos: [] });
      if (path.includes('/analytics/incidents?')) return makeResponse(200, { datos: [] });
      return makeResponse(404);
    },
  });

  const installation = { id: '41', organizacion_id: '88' };
  await Promise.all([
    api.fetchDashboardData(saved, installation, 6),
    api.fetchDashboardData(saved, installation, 24),
  ]);

  assert.equal(refreshCount, 1);
  assert.equal(freshResponseCount, 6);
  assert.deepEqual(storage.value, renewed);
  assert.equal(storage.saves.length, 1);
  assert.equal(seenAuthorization.filter((token) => token === 'Bearer access-old').length, 6);
  assert.equal(seenAuthorization.filter((token) => token === 'Bearer access-new').length, 6);
});

test('una renovación rechazada borra la sesión y no repite un endpoint protegido', async () => {
  const storage = makeStorage(makeSession());
  let protectedRequestCount = 0;
  const api = createApiClient({
    baseUrl: 'https://api.example.test',
    storage,
    fetchImpl: async (url) => {
      if (String(url).endsWith('/auth/android/refresh')) {
        return makeResponse(401, { codigo: 'SESION_VENCIDA', mensaje: 'Sesión vencida.' });
      }
      protectedRequestCount += 1;
      return makeResponse(401, { codigo: 'SESION_INVALIDA' });
    },
  });

  await assert.rejects(
    api.fetchAccessibleInstallations(storage.value),
    (error) => error.status === 401 && error.code === 'SESION_VENCIDA',
  );
  assert.equal(protectedRequestCount, 1);
  assert.equal(storage.clears, 1);
  assert.equal(storage.value, null);
});

test('el acceso fuera del alcance autorizado de la API produce error explícito', async () => {
  const api = createApiClient({
    baseUrl: 'https://api.example.test',
    storage: makeStorage(makeSession()),
    fetchImpl: async () => makeResponse(403, { codigo: 'PERMISO_DENEGADO', mensaje: 'Permiso insuficiente.' }),
  });

  await assert.rejects(
    api.fetchDashboardData(makeSession(), { id: '999', organizacion_id: '88' }),
    (error) => error.status === 403 && error.message === 'Permiso insuficiente.',
  );
});
