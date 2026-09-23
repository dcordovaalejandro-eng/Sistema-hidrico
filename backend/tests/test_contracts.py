import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

CONTRACTS = Path(__file__).resolve().parents[2] / 'contracts'


def read(name):
    return json.loads((CONTRACTS / name).read_text(encoding='utf-8'))


def test_full_openapi_validation():
    validate(read('openapi.json'))


@pytest.mark.parametrize('name', ['telemetria_simulada', 'reloj_desconocido', 'estado_simulado', 'recepcion', 'rechazo'])
def test_valid_iot_examples(name):
    schema = read('iot-recepcion.schema.json' if name in ('recepcion', 'rechazo') else 'iot-v1.schema.json')
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(read(f'examples/{name}.json'))


def test_invalid_example_rejected():
    validator = Draft202012Validator(read('iot-v1.schema.json'), format_checker=FormatChecker())
    assert not validator.is_valid(read('examples/invalido_valor_nulo.json'))


def test_iot_schema_accepts_quality_and_turbidity_channels():
    schema = read('iot-v1.schema.json')
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    message = {
        'schema_version': 1,
        'uid': 'SIM-TEST-DEVICE-0001',
        'boot_id': '12345678-1234-4234-8234-123456789abc',
        'secuencia': '7',
        'tipo': 'telemetria',
        'capturado_en': '2026-01-01T00:00:00.000Z',
        'reloj_valido': True,
        'origen': 'real',
        'lecturas': [
            {'canal': 'ph', 'magnitud': 'ph', 'valor': 7.2, 'calidad': 'valida', 'error_codigo': None, 'contador_epoch': None},
            {'canal': 'turbidez', 'magnitud': 'turbidez_ntu', 'valor': 1.5, 'calidad': 'valida', 'error_codigo': None, 'contador_epoch': None},
        ],
    }
    assert validator.is_valid(message)
