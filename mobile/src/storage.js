import AsyncStorage from '@react-native-async-storage/async-storage';
import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

const { createSessionStorage } = require('./sessionStorage');
const { createDashboardCache } = require('./dashboardCache');

const secureStoreAdapter = {
  async getItemAsync(key) {
    return SecureStore.getItemAsync(key, {
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });
  },
  async setItemAsync(key, value) {
    return SecureStore.setItemAsync(key, value, {
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });
  },
  async deleteItemAsync(key) {
    return SecureStore.deleteItemAsync(key, {
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });
  },
};

const dashboardCache = createDashboardCache({ secureStore: secureStoreAdapter });

const sessionStorage = createSessionStorage({
  platform: Platform.OS,
  secureStore: secureStoreAdapter,
  legacyStore: AsyncStorage,
  dashboardCache,
});

export const saveSession = sessionStorage.saveSession;
export const loadSession = sessionStorage.loadSession;
export const clearSession = sessionStorage.clearSession;
export const saveDashboardCache = dashboardCache.save;
export const getDashboardCache = dashboardCache.get;
export const getLatestDashboardCache = dashboardCache.getLatest;
export const clearDashboardCacheForUser = dashboardCache.clearUser;
