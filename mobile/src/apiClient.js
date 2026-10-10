'use strict';

const REQUEST_TIMEOUT_MS = 15000;

function apiError(message, status, code) {
  const error = new Error(message);
  error.status = status;
  error.code = code;
  return error;
}

async function readResponse(response) {
  if (response.status === 204) return null;
  return response.json().catch(() => null);
}

function createApiClient({ baseUrl, fetchImpl = globalThis.fetch, storage }) {
  if (!baseUrl || typeof fetchImpl !== 'function' || !storage) {
    throw new TypeError('La API móvil necesita dirección, fetch y almacenamiento configurados.');
  }

  const apiBase = baseUrl.trim().replace(/\/+$/, '');
  let refreshInFlight = null;

  async function refreshSession(previousSession) {
    if (!refreshInFlight) {
      refreshInFlight = (async () => {
        const storedSession = await storage.loadSession().catch(() => null);
        const session = storedSession?.usuario?.id === previousSession?.usuario?.id
          ? storedSession
          : previousSession;

        if (!session?.refresh_token) {
          await storage.clearSession();
          throw apiError('La sesión venció. Inicia sesión de nuevo.', 401, 'SESION_VENCIDA');
        }

        const response = await fetchImpl(`${apiBase}/api/v1/auth/android/refresh`, {
          method: 'POST',
          headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: session.refresh_token }),
        });
        const payload = await readResponse(response);

        if (!response.ok) {
          await storage.clearSession();
          throw apiError(
            response.status === 401
              ? 'La sesión venció. Inicia sesión de nuevo.'
              : (payload?.mensaje || 'No se pudo renovar la sesión.'),
            response.status,
            payload?.codigo,
          );
        }

        const renewedSession = {
          ...session,
          ...payload,
          usuario: payload?.usuario || session.usuario,
        };
        if (!renewedSession.access_token || !renewedSession.refresh_token) {
          await storage.clearSession();
          throw apiError('El servidor devolvió una sesión incompleta.', 502, 'RESPUESTA_INVALIDA');
        }
        await storage.saveSession(renewedSession);
        return renewedSession;
      })().finally(() => {
        refreshInFlight = null;
      });
    }
    return refreshInFlight;
  }

  async function request(path, session, options = {}) {
    const { method = 'GET', body, retryAuthentication = true } = options;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    let response;

    try {
      const headers = { Accept: 'application/json' };
      if (session?.access_token) headers.Authorization = `Bearer ${session.access_token}`;
      if (body !== undefined) headers['Content-Type'] = 'application/json';

      response = await fetchImpl(`${apiBase}${path}`, {
        method,
        headers,
        ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
        signal: controller.signal,
      });
    } catch (error) {
      const aborted = error?.name === 'AbortError';
      throw apiError(
        aborted
          ? 'La API tardó demasiado. Comprueba la conexión e inténtalo de nuevo.'
          : 'No se pudo conectar con la API. Comprueba la red y la dirección configurada.',
        0,
        aborted ? 'TIEMPO_AGOTADO' : 'SIN_CONEXION',
      );
    } finally {
      clearTimeout(timeout);
    }

    if (response.status === 401 && retryAuthentication && session?.refresh_token) {
      const renewedSession = await refreshSession(session);
      return request(path, renewedSession, { ...options, retryAuthentication: false });
    }

    const payload = await readResponse(response);
    if (!response.ok) {
      if (response.status === 401) await storage.clearSession();
      throw apiError(
        payload?.mensaje
          || (response.status === 401
            ? 'La sesión ya no es válida. Inicia sesión de nuevo.'
            : 'La API rechazó la solicitud.'),
        response.status,
        payload?.codigo,
      );
    }
    return payload;
  }

  async function listAllPages(path, session) {
    const results = [];
    let cursor = null;

    for (let page = 0; page < 10; page += 1) {
      const query = new URLSearchParams({ limite: '100' });
      if (cursor) query.set('cursor', cursor);
      const response = await request(`${path}?${query.toString()}`, session);
      if (!Array.isArray(response?.datos)) {
        throw apiError('La API devolvió una lista de instalaciones inesperada.', 502, 'RESPUESTA_INVALIDA');
      }
      results.push(...response.datos);
      cursor = response.siguiente_cursor || null;
      if (!cursor) return results;
    }

    if (cursor) {
      throw apiError('El número de resultados supera el límite de páginas móviles.', 422, 'LIMITE_DE_PAGINACION');
    }
    return results;
  }

  async function loginAndroid({ email, password }) {
    const response = await fetchImpl(`${apiBase}/api/v1/auth/android/login`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.trim(), password }),
    });
    const payload = await readResponse(response);

    if (!response.ok) {
      throw apiError(
        payload?.mensaje || 'No se pudo iniciar sesión. Comprueba los datos o la conexión con la API.',
        response.status,
        payload?.codigo,
      );
    }
    return payload;
  }

  function logoutAndroid(session) {
    if (!session?.access_token) return Promise.resolve(null);
    return request('/api/v1/auth/logout', session, { method: 'POST' });
  }

  async function fetchAccessibleInstallations(session) {
    const organizations = await listAllPages('/api/v1/organizaciones', session);
    const installations = [];

    for (const organization of organizations) {
      const resources = await listAllPages(
        `/api/v1/organizaciones/${encodeURIComponent(organization.id)}/instalaciones`,
        session,
      );
      for (const installation of resources) {
        installations.push({
          ...installation,
          organizacion_id: organization.id,
          organizacion_nombre: organization.nombre,
        });
      }
    }
    return installations;
  }

  async function fetchDashboardData(session, installation, horizon = 24) {
    const id = encodeURIComponent(installation.id);
    const organizationId = encodeURIComponent(installation.organizacion_id);
    const query = new URLSearchParams({
      instalacion_id: String(installation.id),
      origen: 'real',
      horizonte: String(horizon),
    });

    const [overview, deviceSummary, incidents] = await Promise.all([
      request(`/api/v1/analytics/overview?${query.toString()}`, session),
      request(`/api/v1/organizaciones/${organizationId}/instalaciones/${id}/resumen?origen=real`, session),
      request(`/api/v1/analytics/incidents?${query.toString()}`, session),
    ]);

    return {
      overview,
      deviceSummary,
      incidents: Array.isArray(incidents?.datos) ? incidents.datos : [],
      installation,
      fetchedAt: new Date().toISOString(),
    };
  }

  async function fetchIncidentHistory(session, installation) {
    const query = new URLSearchParams({
      instalacion_id: String(installation.id),
      origen: 'real',
      limite: '100',
    });
    const response = await request(`/api/v1/analytics/incidents?${query.toString()}`, session);
    return Array.isArray(response?.datos) ? response.datos : [];
  }

  function linkHidroSense(session, installation, activation) {
    if (!installation?.organizacion_id || !installation?.id) {
      throw apiError('Selecciona una instalación autorizada.', 422, 'INSTALACION_REQUERIDA');
    }
    return request(`/api/v1/organizaciones/${encodeURIComponent(installation.organizacion_id)}`
      + `/instalaciones/${encodeURIComponent(installation.id)}/vinculaciones`, session, {
      method: 'POST', body: activation,
    });
  }

  return {
    loginAndroid,
    logoutAndroid,
    fetchAccessibleInstallations,
    fetchDashboardData,
    fetchIncidentHistory,
    linkHidroSense,
  };
}

module.exports = { createApiClient };
