'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { selectPreferredInstallation } = require('./installationSelection');

const available = [
  { id: '101', organizacion_id: '7' },
  { id: '202', organizacion_id: '7' },
];

test('mantiene la sede elegida cuando el selector se guarda como objeto o ID', () => {
  assert.equal(selectPreferredInstallation(available, { id: '202', organizationId: '7' }), available[1]);
  assert.equal(selectPreferredInstallation(available, '202'), available[1]);
});

test('usa la primera sede autorizada si no hay seleccion previa', () => {
  assert.equal(selectPreferredInstallation(available, null), available[0]);
  assert.equal(selectPreferredInstallation([], null), null);
});
