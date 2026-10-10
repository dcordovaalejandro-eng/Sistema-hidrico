const test = require('node:test');
const assert = require('node:assert/strict');

const { parseDeviceActivationQr } = require('./deviceActivationQr');

const token = 'activation-token-with-more-than-32-characters';

test('acepta solo el sobre QR de activación versionado y devuelve el payload mínimo', () => {
  const parsed = parseDeviceActivationQr(JSON.stringify({
    schema_version: 1,
    uid: 'HS-01:AB',
    codigo_activacion: token,
  }));
  assert.deepEqual(parsed, { uid: 'HS-01:AB', codigo_activacion: token });
});

test('rechaza QR ajenos, esquema incorrecto, UID inseguro y secreto fuera de límites', () => {
  const invalid = [
    'https://example.test/activate?uid=HS-01',
    JSON.stringify({ schema_version: 2, uid: 'HS-01', codigo_activacion: token }),
    JSON.stringify({ schema_version: 1, uid: 'hs-01', codigo_activacion: token }),
    JSON.stringify({ schema_version: 1, uid: 'HS-01', codigo_activacion: 'short' }),
    JSON.stringify({ schema_version: 1, uid: 'HS-01', codigo_activacion: token, email: 'private@example.test' }),
  ];
  for (const value of invalid) {
    assert.throws(() => parseDeviceActivationQr(value), /formato de activación válido/);
  }
});

test('limita el tamaño bruto para evitar payloads QR sobredimensionados', () => {
  assert.throws(() => parseDeviceActivationQr('x'.repeat(2049)), /formato de activación válido/);
});
