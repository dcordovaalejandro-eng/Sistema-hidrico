import { API_BASE_URL } from './config';
import { clearSession, loadSession, saveSession } from './storage';

const { createApiClient } = require('./apiClient');

const api = createApiClient({
  baseUrl: API_BASE_URL,
  storage: { clearSession, loadSession, saveSession },
});

export const loginAndroid = api.loginAndroid;
export const logoutAndroid = api.logoutAndroid;
export const fetchAccessibleInstallations = api.fetchAccessibleInstallations;
export const fetchDashboardData = api.fetchDashboardData;
export const fetchIncidentHistory = api.fetchIncidentHistory;
export const linkHidroSense = api.linkHidroSense;
