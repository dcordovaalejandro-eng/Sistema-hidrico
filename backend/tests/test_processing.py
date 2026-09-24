import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.services.analytics.processing import build_pipeline
from scripts.build_analytics_dataset import export, load_simulation

START = datetime(2026, 9, 21, 5, tzinfo=timezone.utc)


def row(index, value, **changes):
    return dict(timestamp=START + timedelta(hours=index), instalacion_id='1', punto_id='1',
                sensor_id='1', origen='simulado', variable='nivel_cm', valor=value,
                calidad='valida', **changes)


def run(rows, days=1):
    return build_pipeline(rows, start=START, end=START + timedelta(days=days), cadence_seconds=3600)


def hours(result):
    return [r for r in result['agregados'] if r['granularidad'] == 'hora']


def test_gap_is_not_zero_and_coverage_is_temporal():
    result = run([row(0, 10), row(2, 30)])
    h = hours(result)
    assert h[0]['valor'] == 10 and h[0]['cobertura'] == 1
    assert h[1]['valor'] is None and h[1]['cobertura'] == 0 and h[1]['calidad'] == 'sin_datos'
    daily = next(r for r in result['agregados'] if r['granularidad'] == 'dia')
    assert daily['valor'] == 20 and daily['cobertura'] == pytest.approx(2 / 24)
    minute = result['agregados'][1]
    assert minute['cobertura'] is None and minute['calidad'] == 'sin_resolucion'


def test_invalid_duplicate_and_scope():
    bad = row(1, float('nan'))
    other = {**row(0, 99), 'origen': 'real'}
    third = {**row(0, 55), 'instalacion_id': '2'}
    result = run([row(0, 10), row(0, 10), bad, other, third, None, {**row(2, 2), 'timestamp': None}])
    assert result['manifest']['series'] == 3
    assert result['manifest']['duplicates'] == 1
    assert result['manifest']['rejected_rows'] == 3
    assert {r['valor'] for r in hours(result) if r['valor'] is not None} == {10, 99, 55}
    with pytest.raises(ValueError, match='incompatibles'):
        run([row(0, 10), row(0, 11)])


def test_counter_reset_gap_and_calibration():
    values = [0, 60, 120, 5, 65, None, 185, 245]
    rows = [{**row(i, v), 'variable': 'contador_l', 'contador_epoch': 0 if i < 3 else 1}
            for i, v in enumerate(values)]
    rows[7]['calibracion_id'] = 2
    result = run(rows)
    h = hours(result)
    assert [r['valor'] for r in h[:7]] == [60, 60, None, 60, None, None, None]
    assert result['agregados'][0]['valor'] == 1
    assert result['agregados'][0]['calidad'] == 'estimado'
    daily = next(r for r in result['agregados'] if r['granularidad'] == 'dia')
    assert daily['valor'] == 180 and daily['cobertura'] == pytest.approx(3 / 24)


def test_features_no_future_leakage_and_chronological_partitions():
    rows = [row(i, i) for i in range(72)]
    original = run(rows, days=3)
    changed = run([{**r, 'valor': 999} if i >= 24 else r for i, r in enumerate(rows)], days=3)
    before, after = original['forecasting'][24], changed['forecasting'][24]
    assert before['features'] == after['features']
    assert before['features']['lag_1h'] == 23 and before['features']['lag_24h'] == 0
    assert before['features']['media_24h'] == 11.5 and before['apto']
    assert not original['forecasting'][23]['apto']
    assert after['objetivo'] == 999
    partitions = [r['particion'] for r in original['forecasting']]
    assert partitions == sorted(partitions, key=['train', 'validation', 'test'].index)
    assert original['anomalias'][24]['disponible_en'] == before['objetivo_fin']


def test_reproducible_and_bounded():
    rows = [row(0, 1), row(1, 2)]
    assert run(rows) == run(list(reversed(rows)))
    assert run([])['agregados'] == []
    with pytest.raises(ValueError, match='intervalos'):
        build_pipeline(rows, start=START, end=START + timedelta(days=1), cadence_seconds=3600, max_buckets=1)
    with pytest.raises(ValueError, match='Ventana'):
        build_pipeline(rows, start=START + timedelta(hours=1), end=START + timedelta(days=1), cadence_seconds=3600)


def test_h11_to_h12_and_export(tmp_path):
    source = Path(__file__).resolve().parents[1] / 'fixtures/hito11'
    source_manifest, rows = load_simulation(source)
    result = run(rows)
    assert result['manifest']['series'] == 30
    assert len(result['forecasting']) == len(result['anomalias']) == 720
    assert all(r['origen'] == 'simulado' for r in result['agregados'])
    normal = next(r for r in result['agregados'] if r['granularidad'] == 'dia'
                  and r['variable'] == 'consumo_l' and r['instalacion_id'] == 'SIM-H11-HOGAR-NORMAL')
    last_counter = next(r['valor'] for r in rows if r['instalacion_id'] == 'SIM-H11-HOGAR-NORMAL'
                        and r['variable'] == 'contador_l' and r['timestamp'] == START + timedelta(days=1))
    assert normal['valor'] == pytest.approx(last_counter) and normal['cobertura'] == 1
    a, b = tmp_path / 'a', tmp_path / 'b'
    export(source, a)
    manifest = export(source, b)
    assert manifest['source_dataset_id'] == source_manifest['dataset_id']
    for name in [*manifest['files'], 'manifest.json']:
        assert (a / name).read_bytes() == (b / name).read_bytes()
        if name in manifest['files']:
            assert hashlib.sha256((a / name).read_bytes()).hexdigest() == manifest['files'][name]['sha256']
    with pytest.raises(FileExistsError):
        export(source, a)


def test_partial_hour_and_out_of_grid():
    rows = [row(0, 10), {**row(0, 30), 'timestamp': START + timedelta(minutes=15)},
            {**row(0, 80), 'timestamp': START + timedelta(minutes=20)}]
    result = build_pipeline(rows, start=START, end=START + timedelta(days=1), cadence_seconds=900)
    h = hours(result)[0]
    assert h['valor'] == 20 and h['cobertura'] == .5 and h['calidad'] == 'parcial'
    assert h['muestras_esperadas'] == 4 and h['muestras_validas'] == 2
    assert result['rechazos'] == [{'fila': 2, 'codigo': 'fuera_de_cadencia'}]


def test_no_bridge_over_missing_counter_and_redundant_sensors():
    rows = [{**row(i, i * 10), 'variable': 'contador_l', 'contador_epoch': 0} for i in (0, 1, 3, 4)]
    rows += [{**r, 'sensor_id': '2'} for r in rows]
    result = run(rows)
    assert result['manifest']['series'] == 2
    assert all(r['valor'] is None for r in hours(result) if r['inicio_utc'] in (
        '2026-09-21T06:00:00.000Z', '2026-09-21T07:00:00.000Z'))
    assert {r['sensor_id'] for r in result['forecasting']} == {'1', '2'}


def test_future_missing_and_suspect_values_do_not_fill_history():
    rows = [row(i, i) for i in range(48)]
    rows[5]['calidad'] = 'sospechosa'
    result = run(rows, days=2)
    assert hours(result)[5]['valor'] is None
    assert result['forecasting'][24]['features']['media_24h'] is None
    assert not result['forecasting'][24]['apto']
    assert result['forecasting'][30]['apto']
