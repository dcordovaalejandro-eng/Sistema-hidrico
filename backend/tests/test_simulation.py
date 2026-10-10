import hashlib
import json
from datetime import datetime
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from scripts.generate_simulation import build, export, PROFILES, SCENARIOS


@pytest.fixture(scope='module')
def dataset():
    return build(days=2, step_seconds=3600)


def test_contract_scope_and_unique_keys(dataset):
    manifest, messages, labels = dataset
    schema = json.loads((Path(__file__).resolve().parents[2] / 'contracts/iot-v1.schema.json').read_text(encoding='utf-8'))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for message in messages:
        validator.validate(message)
    assert manifest['message_count'] == len(messages) == 15 * 49
    assert len(labels) == len(messages)
    assert all(r['origen'] == 'simulado' for r in messages + labels + manifest['devices'])
    keys = lambda rows: [(r['uid'], r['boot_id'], r['secuencia']) for r in rows]
    assert len(set(keys(messages))) == len(messages)
    assert keys(messages) == keys(labels)
    assert {(d['perfil'], d['escenario']) for d in manifest['devices']} == {
        (p, s) for p in PROFILES for s in SCENARIOS}


def test_events_and_counter_physics(dataset):
    _, messages, labels = dataset
    previous = {}
    events = set()
    for message, label in zip(messages, labels):
        uid = message['uid']
        flow, counter = message['lecturas']
        events.add(label['evento_inyectado'])
        if label['evento_inyectado'] == 'fallo_sensor':
            assert flow['valor'] is None and counter['valor'] is None
            assert flow['calidad'] == counter['calidad'] == 'sin_dato'
        elif uid in previous and previous[uid][0] is not None:
            assert counter['valor'] - previous[uid][0] == pytest.approx(label['volumen_simulado_l'], abs=1e-5)
        if uid in previous:
            assert int(message['secuencia']) == previous[uid][1] + 1
        previous[uid] = (counter['valor'], int(message['secuencia']))
        if label['evento_inyectado'] == 'nocturno':
            local_hour = (datetime.fromisoformat(message['capturado_en'].replace('Z', '+00:00')).hour - 6) % 24
            assert 1 <= local_hour < 5
    assert events == set(SCENARIOS)


def test_deterministic_export_and_hashes(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    export(a, days=1, step_seconds=3600)
    manifest = export(b, days=1, step_seconds=3600)
    for name in ('manifest.json', 'mensajes.jsonl', 'etiquetas.jsonl'):
        assert (a / name).read_bytes() == (b / name).read_bytes()
    for name, metadata in manifest['files'].items():
        content = (b / name).read_bytes()
        assert hashlib.sha256(content).hexdigest() == metadata['sha256']
        assert len(content) == metadata['bytes']
    with pytest.raises(FileExistsError):
        export(a, days=1, step_seconds=3600)
    assert build(days=1, step_seconds=3600, seed=1)[1] != build(days=1, step_seconds=3600, seed=2)[1]


def test_six_week_backtest_simulation_is_versioned_and_labeled():
    manifest, messages, labels = build(days=42, step_seconds=3600, seed=20261009)

    assert manifest['origen'] == 'simulado'
    assert manifest['config']['days'] == 42
    assert manifest['message_count'] == len(messages) == 15 * (42 * 24 + 1)
    assert manifest['label_count'] == len(labels) == len(messages)
    assert all(row['origen'] == 'simulado' for row in messages + labels)


def test_scenarios_against_control_and_recovery(dataset):
    _, messages, labels = dataset
    control = {(label['perfil'], message['secuencia']): message['lecturas'][0]['valor']
               for message, label in zip(messages, labels) if label['escenario'] == 'normal'}
    volumes, events_per_device = {}, {}
    for message, label in zip(messages, labels):
        uid = message['uid']
        volumes[uid] = volumes.get(uid, 0) + label['volumen_simulado_l']
        events_per_device.setdefault(uid, set()).add(label['evento_inyectado'])
        flow, counter = message['lecturas']
        if flow['valor'] is not None:
            extra = {'normal': 0, 'pico': 10, 'nocturno': 1.5, 'fuga_posible': .8}[label['evento_inyectado']]
            assert flow['valor'] == pytest.approx(control[label['perfil'], message['secuencia']] + extra)
            # Incluye recuperación del fallo: totalizador no pierde litros del hueco.
            assert counter['valor'] == pytest.approx(volumes[uid], abs=1e-5)
    for profile in PROFILES:
        for scenario in SCENARIOS:
            assert scenario in events_per_device[f'SIM-H11-{profile.upper()}-{scenario.upper()}']


def test_repository_sample_reproduces():
    directory = Path(__file__).resolve().parents[1] / 'fixtures/hito11'
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    generated, messages, labels = build(**manifest['config'])
    assert generated['dataset_id'] == manifest['dataset_id']
    for filename, rows in [('mensajes.jsonl', messages), ('etiquetas.jsonl', labels)]:
        from scripts.generate_simulation import encode
        expected = ''.join(encode(row) + '\n' for row in rows).encode('utf-8')
        assert (directory / filename).read_bytes() == expected
        assert hashlib.sha256(expected).hexdigest() == manifest['files'][filename]['sha256']


@pytest.mark.parametrize('config', [dict(start='2026-01-01T00:00:00'), dict(days=0),
                                   dict(days=43), dict(step_seconds=7), dict(step_seconds=999),
                                   dict(start='2026-01-01T00:00:00+05:00')])
def test_invalid_configuration(config):
    with pytest.raises(ValueError):
        build(**config)
