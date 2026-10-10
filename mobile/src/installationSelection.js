'use strict';

function selectPreferredInstallation(available, preferred) {
  const preferredId = typeof preferred === 'object' ? preferred?.id : preferred;
  return available.find((item) => String(item.id) === String(preferredId)) || available[0] || null;
}

module.exports = { selectPreferredInstallation };
