import { API_BASE_URL } from './config';

export async function loginAndroid({ email, password }) {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/android/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    const message = errorPayload.detail || 'La autenticación falló.';
    throw new Error(message);
  }

  return response.json();
}

export async function fetchDashboardSummary(accessToken) {
  return {
    installed: 'Reservorio Principal',
    lastUpdated: 'Hace 4 min',
    metrics: [
      { label: 'Nivel', value: '68%', suffix: '', trend: '+2.0%' },
      { label: 'Consumo', value: '12.4', suffix: 'L/min', trend: '+5.0%' },
      { label: 'Presión', value: '2.8', suffix: 'bar', trend: '-3.0%' },
      { label: 'Alertas', value: '3', suffix: 'act.', trend: '2 crit.' },
    ],
    alerts: [
      { id: 'A-101', title: 'Presión baja', severity: 'alta', description: 'La presión del sistema está por debajo del rango operativo.', time: 'Hace 12 min', status: 'Activa' },
      { id: 'A-102', title: 'Consumo nocturno', severity: 'media', description: 'Se observa un consumo por encima del patrón habitual.', time: 'Hace 1 h', status: 'Revisar' },
    ],
  };
}
