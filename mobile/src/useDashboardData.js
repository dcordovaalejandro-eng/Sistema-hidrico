import { useCallback, useEffect, useRef, useState } from 'react';

import { fetchAccessibleInstallations, fetchDashboardData } from './api';
import { getDashboardCache, getLatestDashboardCache, saveDashboardCache } from './storage';
const { isOfflineFailure } = require('./dashboardCache');
const { selectPreferredInstallation } = require('./installationSelection');

export function useDashboardData(session, horizon = 24) {
  const [installations, setInstallations] = useState([]);
  const [installation, setInstallation] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [offline, setOffline] = useState(false);
  const requestId = useRef(0);
  const selectedId = useRef(null);

  const load = useCallback(async (preferredInstallationId = selectedId.current) => {
    const preferredId = typeof preferredInstallationId === 'object'
      ? preferredInstallationId?.id : preferredInstallationId;
    const preferredOrganizationId = typeof preferredInstallationId === 'object'
      ? preferredInstallationId?.organizationId : selectedId.current?.organizationId;
    const currentRequest = ++requestId.current;
    setLoading(true);
    setError('');
    setOffline(false);
    setDashboard(null);

    try {
      let available;
      try {
        available = await fetchAccessibleInstallations(session);
      } catch (installationError) {
        if (!isOfflineFailure(installationError)) throw installationError;
        const cached = preferredId && preferredOrganizationId
          ? await getDashboardCache(String(session?.usuario?.id), preferredOrganizationId,
            preferredId).catch(() => null)
          : null;
        const snapshot = cached || await getLatestDashboardCache(String(session?.usuario?.id)).catch(() => null);
        if (!snapshot) throw installationError;
        if (requestId.current !== currentRequest) return;
        setInstallation(snapshot.installation);
        selectedId.current = { id: String(snapshot.installation.id), organizationId: String(snapshot.installation.organizacion_id) };
        setInstallations([snapshot.installation]);
        setDashboard(snapshot);
        setOffline(true);
        return;
      }
      if (requestId.current !== currentRequest) return;

      setInstallations(available);
      const selected = selectPreferredInstallation(available, preferredId);
      selectedId.current = selected ? { id: String(selected.id), organizationId: String(selected.organizacion_id) } : null;
      setInstallation(selected);

      if (!selected) {
        setLoading(false);
        return;
      }

      let result;
      try {
        result = await fetchDashboardData(session, selected, horizon);
      } catch (dashboardError) {
        if (!isOfflineFailure(dashboardError)) throw dashboardError;
        const cached = await getDashboardCache(String(session?.usuario?.id), selected.organizacion_id, selected.id)
          .catch(() => null);
        if (!cached) throw dashboardError;
        if (requestId.current !== currentRequest) return;
        setDashboard(cached);
        setOffline(true);
        return;
      }
      if (requestId.current !== currentRequest) return;
      await saveDashboardCache(String(session?.usuario?.id), result).catch(() => false);
      setDashboard(result);
    } catch (loadError) {
      if (requestId.current !== currentRequest) return;
      if (loadError?.status === 401 || loadError?.code === 'SESION_VENCIDA') {
        setError('Tu sesión venció. Cierra sesión e inicia de nuevo.');
      } else {
        setError(loadError?.message || 'No se pudieron consultar los datos de la API.');
      }
    } finally {
      if (requestId.current === currentRequest) setLoading(false);
    }
  }, [session, horizon]);

  const selectInstallation = useCallback((id) => {
    const selected = installations.find((item) => String(item.id) === String(id));
    selectedId.current = selected
      ? { id: String(selected.id), organizationId: String(selected.organizacion_id) }
      : { id: String(id), organizationId: String(installation?.organizacion_id) };
    return load(String(id));
  }, [installations, installation, load]);

  useEffect(() => {
    load();
    return () => { requestId.current += 1; };
  }, [load]);

  return {
    installations,
    installation,
    dashboard,
    loading,
    error,
    offline,
    load,
    selectInstallation,
  };
}
