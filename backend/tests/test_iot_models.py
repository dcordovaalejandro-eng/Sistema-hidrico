from pydantic import ValidationError
import pytest

from app.api.iot_models import IoTMessage


BOOT = '9c1f9a9c-8260-4f7e-94cc-8e18dc1ac55b'


def message(**overrides):
    value = {
        'schema_version': 1,
        'uid': 'HS-001',
        'boot_id': BOOT,
        'secuencia': '0',
        'tipo': 'telemetria',
        'capturado_en': '2026-10-09T10:20:30.123Z',
        'reloj_valido': True,
        'origen': 'real',
        'lecturas': [{'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': 20.5,
                      'calidad': 'valida'}],
    }
    value.update(overrides)
    return value


def test_valid_telemetry_preserves_utc_millis_and_zero_sequence():
    parsed = IoTMessage.model_validate(message())
    assert parsed.secuencia == '0'
    assert parsed.capturado_en.isoformat(timespec='milliseconds') == '2026-10-09T10:20:30.123+00:00'
    assert parsed.lecturas[0].valor == 20.5


def test_missing_measurement_is_not_coerced_to_zero():
    parsed = IoTMessage.model_validate(message(lecturas=[{
        'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': None,
        'calidad': 'sin_dato', 'error_codigo': 'SENSOR_SIN_LECTURA',
    }]))
    assert parsed.lecturas[0].valor is None


@pytest.mark.parametrize('reading', [
    {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': None, 'calidad': 'valida'},
    {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': -1, 'calidad': 'valida'},
    {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': None, 'calidad': 'sin_dato'},
    {'canal': 'caudal', 'magnitud': 'contador_l', 'valor': 1, 'calidad': 'valida'},
    {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': 1, 'calidad': 'valida', 'contador_epoch': 1},
])
def test_rejects_inconsistent_readings(reading):
    with pytest.raises(ValidationError):
        IoTMessage.model_validate(message(lecturas=[reading]))


@pytest.mark.parametrize('overrides', [
    {'capturado_en': '2026-10-09T10:20:30.1234Z'},
    {'capturado_en': '2026-10-09T10:20:30.123+00:00'},
    {'capturado_en': None, 'reloj_valido': True},
    {'schema_version': 2},
    {'secuencia': '01'},
    {'uid': 'hs-001'},
    {'tipo': 'telemetria', 'lecturas': []},
    {'tipo': 'estado', 'lecturas': [{'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': 1, 'calidad': 'valida'}]},
    {'lecturas': [
        {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': 1, 'calidad': 'valida'},
        {'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': 2, 'calidad': 'valida'},
    ]},
])
def test_rejects_invalid_message_contract(overrides):
    with pytest.raises(ValidationError):
        IoTMessage.model_validate(message(**overrides))


def test_rejects_unknown_fields_and_too_many_readings():
    with pytest.raises(ValidationError):
        IoTMessage.model_validate(message(extra='unexpected'))
    with pytest.raises(ValidationError):
        IoTMessage.model_validate(message(lecturas=[
            {'canal': f'c{i}', 'magnitud': 'nivel_cm', 'valor': i, 'calidad': 'valida'}
            for i in range(33)
        ]))
