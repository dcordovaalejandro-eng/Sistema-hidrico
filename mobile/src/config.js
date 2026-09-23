export const API_BASE_URL = 'http://127.0.0.1:8000';

export const demoSession = {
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

export const demoMetrics = [
  { label: 'Nivel', value: '68%', suffix: '', trend: '+2.0%' },
  { label: 'Consumo', value: '12.4', suffix: 'L/min', trend: '+5.0%' },
  { label: 'Presión', value: '2.8', suffix: 'bar', trend: '-3.0%' },
  { label: 'Alertas', value: '3', suffix: 'act.', trend: '2 crit.' },
];

export const demoAlerts = [
  { id: 'A-101', title: 'Presión baja', severity: 'alta', description: 'La presión del sistema está por debajo del rango operativo.', time: 'Hace 12 min', status: 'Activa' },
  { id: 'A-102', title: 'Consumo nocturno', severity: 'media', description: 'Se observa un consumo por encima del patrón habitual.', time: 'Hace 1 h', status: 'Revisar' },
  { id: 'A-103', title: 'Nivel bajo', severity: 'baja', description: 'El nivel del reservorio está en el umbral de aviso.', time: 'Hace 2 h', status: 'Activa' },
];
