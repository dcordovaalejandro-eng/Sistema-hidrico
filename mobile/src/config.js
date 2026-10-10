import { Platform } from 'react-native';

const configuredApiUrl = process.env.EXPO_PUBLIC_API_BASE_URL;
const localApiUrl = Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://127.0.0.1:8000';

export const API_BASE_URL = (configuredApiUrl || localApiUrl).trim().replace(/\/+$/, '');
