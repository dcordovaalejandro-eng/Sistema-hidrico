from contextlib import contextmanager

import pytest
from pydantic import ValidationError

import app.provision as provisioning
from app.core.errors import ServiceError
from app.models.prototype import PrototypeModel, supports_channel


def manifest(**changes):
    data = {'codigo': 'YAKU-P1-R1', 'nombre': 'Yaku piloto', 'revision_hardware': 'R1',
            'protocolo_version': '1', 'cadencia_s': 60,
            'canales': [{'canal': 'flujo', 'magnitud': 'caudal_lmin', 'unidad': 'L/min'},
                        {'canal': 'nivel', 'magnitud': 'nivel_cm', 'unidad': 'cm'}]}
    return PrototypeModel.model_validate({**data, **changes})


def test_manifest_declares_unique_channels_and_compatible_units():
    selected = manifest()
    capabilities = selected.model_dump(include={'cadencia_s', 'canales'})
    assert supports_channel(capabilities, 'flujo', 'caudal')
    assert not supports_channel(capabilities, 'flujo', 'nivel')
    assert not supports_channel(capabilities, 'desconocido', 'caudal')
    with pytest.raises(ValidationError, match='Unidad incompatible'):
        manifest(canales=[{'canal': 'flujo', 'magnitud': 'caudal_lmin', 'unidad': 'cm'}])
    with pytest.raises(ValidationError, match='duplicados'):
        manifest(canales=[{'canal': 'flujo', 'magnitud': 'caudal_lmin', 'unidad': 'L/min'}] * 2)


def test_provision_rejects_unknown_model_before_generating_activation(monkeypatch):
    class Repository:
        @contextmanager
        def transaction(self): yield object()
    monkeypatch.setattr(provisioning, 'one', lambda *args, **kwargs: None)
    monkeypatch.setattr(provisioning, 'run', lambda *args, **kwargs: pytest.fail('No debe escribir'))
    with pytest.raises(ServiceError) as exc:
        provisioning.provision(Repository(), 'YAKU-0001', 'real', 'secret:ref', '1.0', 'YAKU-P1-R1')
    assert exc.value.code == 'MODELO_NO_REGISTRADO'


def test_register_model_persists_manifest_without_activation(monkeypatch):
    class Repository:
        @contextmanager
        def transaction(self): yield object()
    calls = []
    monkeypatch.setattr(provisioning, 'one', lambda *args, **kwargs: None)
    monkeypatch.setattr(provisioning, 'run', lambda connection, sql, **params: calls.append((sql, params)))
    assert provisioning.register_model(Repository(), manifest()) == 'YAKU-P1-R1'
    assert '"canales"' in calls[0][1]['capabilities']
    assert all('token' not in str(params) for _, params in calls)


def test_activation_payload_is_versioned_and_contains_only_the_mobile_contract_fields():
    token = 'activation-token-with-more-than-32-characters'
    payload = provisioning.activation_qr_payload('YAKU-0001', token)
    import json
    assert json.loads(payload) == {'schema_version': 1, 'uid': 'YAKU-0001', 'codigo_activacion': token}
    with pytest.raises(ValueError, match='inválido'):
        provisioning.activation_qr_payload('yaku-1', token)
