import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.services.analytics.forecast_evaluation import evaluate
from scripts.evaluate_forecast import run

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
MANIFEST = {'version': 'pipeline-1.0.0', 'source_hash': 'source-v1', 'origen': 'simulado'}


def rows(count=360, installation='1', variable='nivel_cm', value=lambda i: 10 + i):
    return [{'instalacion_id': installation, 'origen': 'simulado', 'punto_id': installation + ':punto',
             'sensor_id': installation + ':sensor', 'variable': variable, 'granularidad': 'hora',
             'inicio_utc': (START + timedelta(hours=i)).isoformat(), 'valor': value(i),
             'calidad': 'completo', 'cobertura': 1} for i in range(count)]


def test_temporal_comparison_selects_linear_trend_and_reports_by_installation():
    result = evaluate(rows() + rows(360, '2', value=lambda i: 100), MANIFEST)
    assert len(result['series']) == 6
    assert len(result['por_instalacion']) == 6
    trend = next(r for r in result['series'] if r['instalacion_id'] == '1' and r['horizonte_h'] == 24)
    assert trend['estado'] == 'evaluable'
    assert trend['seleccionado'] == 'regresion_lineal'
    assert trend['prueba']['regresion_lineal']['mae'] < trend['prueba'][trend['baseline']]['mae']
    assert trend['muestras']['train'] > trend['muestras']['validation'] >= 8
    assert result == evaluate(list(reversed(rows() + rows(360, '2', value=lambda i: 100))), MANIFEST)


def test_test_block_cannot_choose_model_or_train_validation():
    source = rows()
    before = evaluate(source, MANIFEST, (6,))['series'][0]
    changed = [dict(row, valor=10000) if i >= 306 else row for i, row in enumerate(source)]
    after = evaluate(changed, MANIFEST, (6,))['series'][0]
    assert before['seleccionado'] == after['seleccionado']
    assert before['validacion'] == after['validacion']
    assert before['prueba'] != after['prueba']


def test_missing_or_short_history_is_not_silently_interpolated():
    data = rows(72)
    assert evaluate(data, MANIFEST)['series'][0]['estado'] == 'historial insuficiente'
    data[40]['valor'], data[40]['calidad'], data[40]['cobertura'] = None, 'sin_datos', 0
    result = evaluate(data, MANIFEST)
    assert all(r['estado'] == 'historial insuficiente' for r in result['series'])
    full = evaluate(rows(), MANIFEST, (6,))['series'][0]
    missing = rows()
    missing[200]['valor'], missing[200]['calidad'], missing[200]['cobertura'] = None, 'sin_datos', 0
    assert evaluate(missing, MANIFEST, (6,))['series'][0]['muestras']['train'] < full['muestras']['train']
    with pytest.raises(ValueError, match='duplicado'):
        evaluate(data + [data[0]], MANIFEST)


def test_cli_checks_source_hash_and_never_overwrites(tmp_path):
    source = tmp_path / 'source'
    source.mkdir()
    payload = ''.join(json.dumps(row) + '\n' for row in rows()).encode()
    (source / 'agregados.jsonl').write_bytes(payload)
    (source / 'manifest.json').write_text(json.dumps({**MANIFEST, 'files': {
        'agregados.jsonl': {'sha256': hashlib.sha256(payload).hexdigest()}}}), encoding='utf-8')
    destination = tmp_path / 'result.json'
    result = run(source, destination)
    assert json.loads(destination.read_text(encoding='utf-8'))['resultado_id'] == result['resultado_id']
    with pytest.raises(FileExistsError):
        run(source, destination)
    (source / 'agregados.jsonl').write_bytes(payload + b'\n')
    with pytest.raises(ValueError, match='hash'):
        run(source, tmp_path / 'other.json')
