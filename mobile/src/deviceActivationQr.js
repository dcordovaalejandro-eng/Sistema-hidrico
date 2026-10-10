'use strict';

const UID_PATTERN = /^[A-Z0-9][A-Z0-9._:-]{0,79}$/;

function parseDeviceActivationQr(value) {
  if (typeof value !== 'string' || value.length > 2048) {
    throw new Error('El QR no tiene un formato de activación válido.');
  }

  let payload;
  try {
    payload = JSON.parse(value);
  } catch {
    throw new Error('El QR no tiene un formato de activación válido.');
  }

  const keys = payload && typeof payload === 'object' && !Array.isArray(payload)
    ? Object.keys(payload).sort().join(',') : '';
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)
      || keys !== 'codigo_activacion,schema_version,uid'
      || payload.schema_version !== 1
      || typeof payload.uid !== 'string' || !UID_PATTERN.test(payload.uid)
      || typeof payload.codigo_activacion !== 'string'
      || !/^[A-Za-z0-9_-]{32,512}$/.test(payload.codigo_activacion)
      || payload.codigo_activacion.length < 32 || payload.codigo_activacion.length > 512
      || payload.codigo_activacion.trim() !== payload.codigo_activacion) {
    throw new Error('El QR no tiene un formato de activación válido.');
  }

  return { uid: payload.uid, codigo_activacion: payload.codigo_activacion };
}

module.exports = { parseDeviceActivationQr };
