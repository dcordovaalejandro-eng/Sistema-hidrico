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
