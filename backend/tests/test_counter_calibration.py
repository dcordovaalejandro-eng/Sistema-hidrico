"""Regresión: no interpretar un cambio de calibración como consumo."""
from datetime import datetime, timedelta, timezone

import pytest

from app.services.analytics.features import consumption_from_counters


@pytest.mark.parametrize('previous,current', [(1, 2), (None, 2), (1, None)])
def test_calibration_boundary_discards_interval_and_recovers(previous, current):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = [dict(timestamp=start + timedelta(hours=i), punto_id=1, sensor_id=1,
                 variable='contador_l', valor=value, calidad='valida', origen='real',
                 instalacion_id=1, contador_epoch=1, calibracion_id=calibration)
            for i, (value, calibration) in enumerate(
                [(100, previous), (200, current), (225, current)])]
    result = consumption_from_counters(rows, start + timedelta(hours=3))
    assert [(r['timestamp'], r['valor']) for r in result] == [
        (start + timedelta(hours=1), 25)]
    assert result[0]['version_calculo'] == 'deltas-v2'


def test_mid_hour_calibration_change_does_not_claim_complete_coverage():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = [dict(timestamp=start + timedelta(minutes=15*i), punto_id=1, sensor_id=1,
                 variable='contador_l', valor=10*i, calidad='valida', origen='real',
                 instalacion_id=1, contador_epoch=1, calibracion_id=1 if i < 2 else 2)
            for i in range(5)]
    assert consumption_from_counters(rows, start + timedelta(hours=2)) == []
