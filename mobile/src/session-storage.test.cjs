const test = require('node:test');
const assert = require('node:assert/strict');

const { createSessionStorage } = require('./sessionStorage');

function createAdapter(platform = 'android', dashboardCache = null) {
  const events = [];
  const secureData = new Map();
  const legacyKeys = new Set(['yaku-insight-auth']);
  const storage = createSessionStorage({
    platform,
    dashboardCache,
    secureStore: {
      async getItemAsync(key) {
        events.push(`secure-read:${key}`);
        return secureData.get(key) || null;
      },
      async setItemAsync(key, value) {
        events.push(`secure-write:${key}`);
        secureData.set(key, value);
      },
      async deleteItemAsync(key) {
        events.push(`secure-delete:${key}`);
        secureData.delete(key);
      },
    },
    legacyStore: {
      async removeItem(key) {
        events.push(`legacy-remove:${key}`);
        legacyKeys.delete(key);
      },
    },
  });
  return { storage, events, secureData, legacyKeys };
}

const validSession = {
  access_token: 'jwt-de-prueba',
  refresh_token: 'refresh-de-prueba-con-longitud-suficiente-123456',
  usuario: { id: '17' },
};

test('guarda JWT únicamente en almacén seguro y elimina la clave de sesión antigua', async () => {
  const { storage, events, secureData, legacyKeys } = createAdapter();
  await storage.saveSession(validSession);

  assert.deepEqual(JSON.parse([...secureData.values()][0]), validSession);
  assert.deepEqual([...legacyKeys], []);
  assert.ok(events.indexOf('legacy-remove:yaku-insight-auth') < events.indexOf('secure-write:yaku-insight-auth-v2'));
  assert.ok(events.every((event) => !event.startsWith('legacy-write:')));
});

test('nunca restaura un JWT histórico guardado en texto de aplicación', async () => {
  const { storage, events, legacyKeys } = createAdapter();
  legacyKeys.add('yaku-insight-auth');
  const loaded = await storage.loadSession();

  assert.equal(loaded, null);
  assert.deepEqual([...legacyKeys], []);
  assert.ok(events.some((event) => event === 'legacy-remove:yaku-insight-auth'));
  assert.ok(!events.some((event) => event.startsWith('legacy-read:')));
});

test('descarta una sesión protegida corrupta o incompleta', async () => {
  const { storage, events, secureData } = createAdapter();
  secureData.set('yaku-insight-auth-v2', '{no-json');

  assert.equal(await storage.loadSession(), null);
  assert.deepEqual(secureData, new Map());
  assert.ok(events.includes('secure-delete:yaku-insight-auth-v2'));

  secureData.set('yaku-insight-auth-v2', JSON.stringify({ access_token: 'sin refresh token' }));
  assert.equal(await storage.loadSession(), null);
  assert.deepEqual(secureData, new Map());
});

test('invalida sesión local segura y la clave de compatibilidad al cerrar sesión', async () => {
  const { storage, secureData, legacyKeys } = createAdapter();
  await storage.saveSession(validSession);
  legacyKeys.add('yaku-insight-auth');
  await storage.clearSession();

  assert.equal(secureData.size, 0);
  assert.deepEqual([...legacyKeys], []);
});

test('borra la cache de la cuenta anterior al cerrar sesión y al cambiar de cuenta', async () => {
  const cleared = [];
  const dashboardCache = { async clearUser(userId) { cleared.push(userId); } };
  const { storage } = createAdapter('android', dashboardCache);
  await storage.saveSession(validSession);
  await storage.clearSession();
  await storage.saveSession(validSession);
  await storage.saveSession({ ...validSession, usuario: { id: '18' } });
  assert.deepEqual(cleared, ['17', '17']);
});

test('rechaza guardar una sesión incompleta o en web', async () => {
  const { storage } = createAdapter();
  await assert.rejects(storage.saveSession({ access_token: 'incompleto' }), /sesión completa/);

  const { storage: webStorage } = createAdapter('web');
  await assert.rejects(webStorage.saveSession(validSession), /Android e iOS/);
  assert.equal(await webStorage.loadSession(), null);
});
