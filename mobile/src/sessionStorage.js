'use strict';

const SESSION_KEY = 'yaku-insight-auth-v2';
const LEGACY_SESSION_KEY = 'yaku-insight-auth';

function isCompleteSession(session) {
  return Boolean(
    session
    && session.access_token
    && session.refresh_token
    && session.usuario
    && session.usuario.id !== undefined
    && session.usuario.id !== null
    && String(session.usuario.id).length > 0,
  );
}

function createSessionStorage({ platform, secureStore, legacyStore, dashboardCache }) {
  if (!platform || !secureStore || !legacyStore) {
    throw new TypeError('La sesión requiere plataforma y almacenamiento configurados.');
  }

  async function saveSession(session) {
    if (platform === 'web') {
      throw new Error('El almacenamiento de sesiones móviles solo está disponible en Android e iOS.');
    }
    if (!isCompleteSession(session)) throw new Error('La API no devolvió una sesión completa.');

    const previous = await readStoredSession();
    if (previous?.usuario?.id != null && String(previous.usuario.id) !== String(session.usuario.id)) {
      try { await dashboardCache?.clearUser(String(previous.usuario.id)); } catch { /* El nuevo inicio de sesiÃ³n sigue aislado por usuario. */ }
    }

    // Retira el JWT anterior en claro aunque la escritura protegida falle.
    await legacyStore.removeItem(LEGACY_SESSION_KEY);
    await secureStore.setItemAsync(SESSION_KEY, JSON.stringify(session));
  }

  async function loadSession() {
    if (platform === 'web') return null;

    // Deliberadamente no lee ni migra JWT históricos de AsyncStorage.
    await legacyStore.removeItem(LEGACY_SESSION_KEY);
    const raw = await secureStore.getItemAsync(SESSION_KEY);
    if (!raw) return null;

    let session;
    try {
      session = JSON.parse(raw);
    } catch {
      await secureStore.deleteItemAsync(SESSION_KEY);
      return null;
    }

    if (!isCompleteSession(session)) {
      await secureStore.deleteItemAsync(SESSION_KEY);
      return null;
    }
    return session;
  }

  async function clearSession() {
    if (platform !== 'web') {
      const session = await readStoredSession();
      try {
        if (session?.usuario?.id != null) await dashboardCache?.clearUser(String(session.usuario.id));
      } catch { /* La revocación local de la sesión no depende de purgar la caché. */ }
      finally { await secureStore.deleteItemAsync(SESSION_KEY); }
    }
    await legacyStore.removeItem(LEGACY_SESSION_KEY);
  }

  async function readStoredSession() {
    if (platform === 'web') return null;
    const raw = await secureStore.getItemAsync(SESSION_KEY);
    if (!raw) return null;
    try {
      const session = JSON.parse(raw);
      return isCompleteSession(session) ? session : null;
    } catch { return null; }
  }

  return { saveSession, loadSession, clearSession };
}

module.exports = { createSessionStorage };
