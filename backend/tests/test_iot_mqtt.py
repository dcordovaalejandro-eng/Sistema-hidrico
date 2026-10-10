import json

import pytest

from types import SimpleNamespace
from pathlib import Path

import httpx

from app.services.iot_mqtt import MqttIngressHandler, decode_mqtt_message, forward_to_http, receipt_topic
from scripts.run_mqtt_ingress import _api_url, _credentials


UID = 'HS-TEST-01'
BOOT = '01234567-89ab-cdef-0123-456789abcdef'
TOPIC = f'hidrico/v1/dispositivos/{UID}/telemetria'


def envelope(uid=UID, kind='telemetria'):
    return json.dumps({
        'schema_version': 1, 'uid': uid, 'boot_id': BOOT, 'secuencia': '3',
        'tipo': kind, 'capturado_en': None, 'reloj_valido': False,
        'origen': 'real',
        'lecturas': ([{'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': None,
                       'calidad': 'sin_dato', 'error_codigo': 'sensor_timeout',
                       'contador_epoch': None}] if kind == 'telemetria' else []),
    }).encode()


class Response:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        return self.payload


class Http:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


class BrokerClient:
    def __init__(self, rc=0):
        self.rc = rc
        self.published = []
        self.acks = []

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, json.loads(payload), qos, retain))
        return SimpleNamespace(rc=self.rc, mid=77)

    def ack(self, mid, qos):
        self.acks.append((mid, qos))


def receipt(state='persistido'):
    return {'schema_version': 1, 'uid': UID, 'boot_id': BOOT, 'secuencia': '3',
            'estado': state, 'mensaje_id': '42', 'recibido_en': '2026-10-10T12:00:00.000Z'}


def test_mqtt_route_requires_contract_topic_matching_uid_and_kind():
    routed = decode_mqtt_message(TOPIC, envelope())
    assert routed.topic_uid == UID and routed.kind == 'telemetria'
    assert routed.message.uid == UID
    assert decode_mqtt_message(TOPIC, envelope('OTHER-DEVICE')) is None
    assert decode_mqtt_message(TOPIC, envelope(kind='estado')) is None
    assert decode_mqtt_message('devices/HS-TEST-01/telemetria', envelope()) is None
    assert decode_mqtt_message(TOPIC, b'not-json') is None


def test_http_ingress_uses_device_bearer_and_accepts_persisted_or_duplicate_receipts():
    http = Http(Response(201, receipt()))
    routed = decode_mqtt_message(TOPIC, envelope())
    result = forward_to_http(routed.message, 'device-only-secret', http, 'https://api.example')
    url, request = http.calls[0]
    assert url == 'https://api.example/api/v1/iot/mensajes'
    assert request['headers']['Authorization'] == 'Bearer device-only-secret'
    assert request['json']['uid'] == UID
    assert result['estado'] == 'persistido'

    duplicate_http = Http(Response(200, receipt('duplicado')))
    duplicate = forward_to_http(routed.message, 'device-only-secret', duplicate_http, 'https://api.example')
    assert duplicate['estado'] == 'duplicado'


def test_http_permanent_rejection_is_correlated_and_sanitized():
    routed = decode_mqtt_message(TOPIC, envelope())
    http = Http(Response(422, {'codigo': 'CALIBRACION_AUSENTE'}))
    result = forward_to_http(routed.message, 'device-only-secret', http, 'https://api.example')
    assert result == {'schema_version': 1, 'uid': UID, 'boot_id': BOOT,
                      'secuencia': '3', 'estado': 'rechazado',
                      'codigo': 'CALIBRACION_AUSENTE', 'reintentable': False}
    http = Http(Response(422, {'codigo': 'secret-value-must-not-leak'}))
    assert forward_to_http(routed.message, 'token', http, 'https://api.example')['codigo'] == 'SOLICITUD_RECHAZADA'


def test_http_transient_errors_and_malformed_receipts_are_not_acknowledgeable():
    routed = decode_mqtt_message(TOPIC, envelope())
    with pytest.raises(RuntimeError, match='transient'):
        forward_to_http(routed.message, 'token', Http(Response(503, {})), 'https://api.example')
    with pytest.raises(RuntimeError, match='invalid application receipt'):
        forward_to_http(routed.message, 'token', Http(Response(201, {**receipt(), 'secuencia': '99'})),
                        'https://api.example')


def test_receipt_topic_validates_uid():
    assert receipt_topic(UID) == f'hidrico/v1/dispositivos/{UID}/recepcion'
    with pytest.raises(ValueError):
        receipt_topic('wildcard/+')


def test_broker_ack_waits_for_qos1_application_receipt_puback():
    handler = MqttIngressHandler('https://api.example', {UID: 'device-secret'}, Http(Response(201, receipt())))
    broker = BrokerClient()
    incoming = SimpleNamespace(topic=TOPIC, payload=envelope(), mid=12, qos=1)
    handler.on_message(broker, None, incoming)
    assert broker.acks == []
    assert broker.published[0][0] == receipt_topic(UID)
    assert broker.published[0][1]['estado'] == 'persistido'
    assert broker.published[0][2:] == (1, False)

    handler.on_publish(broker, None, 77, SimpleNamespace(is_failure=False), None)
    assert broker.acks == [(12, 1)]


def test_transient_api_failure_keeps_broker_delivery_unacked():
    handler = MqttIngressHandler('https://api.example', {UID: 'device-secret'}, Http(Response(503, {})))
    broker = BrokerClient()
    handler.on_message(broker, None, SimpleNamespace(topic=TOPIC, payload=envelope(), mid=18, qos=1))
    assert broker.published == []
    assert broker.acks == []

    class DisconnectedHttp:
        def post(self, *_args, **_kwargs):
            raise httpx.ConnectError('private transport detail')

    handler = MqttIngressHandler('https://api.example', {UID: 'device-secret'}, DisconnectedHttp())
    handler.on_message(broker, None, SimpleNamespace(topic=TOPIC, payload=envelope(), mid=19, qos=1))
    assert broker.acks == []


def test_uncorrelatable_message_is_discarded_and_rejected_delivery_is_receipted():
    handler = MqttIngressHandler('https://api.example', {UID: 'device-secret'}, Http(Response(422, {'codigo': 'VALIDACION'})))
    broker = BrokerClient()
    handler.on_message(broker, None, SimpleNamespace(topic=TOPIC, payload=b'bad', mid=21, qos=1))
    assert broker.acks == [(21, 1)]

    handler.on_message(broker, None, SimpleNamespace(topic=TOPIC, payload=envelope(), mid=22, qos=1))
    assert broker.published[0][1]['estado'] == 'rechazado'
    handler.on_publish(broker, None, 77, SimpleNamespace(is_failure=True), None)
    assert broker.acks == [(21, 1)]


def test_api_url_requires_https_outside_loopback():
    assert _api_url('https://api.example.test/base/') == 'https://api.example.test/base'
    assert _api_url('http://127.0.0.1:8000') == 'http://127.0.0.1:8000'
    for url in ('http://api.example.test', 'https://user:pass@api.example.test',
                'https://api.example.test?token=secret', 'https://api.example.test#fragment'):
        with pytest.raises(RuntimeError):
            _api_url(url)


def test_device_credentials_load_only_from_external_valid_json(tmp_path):
    secrets_file = tmp_path / 'device-secrets.json'
    secrets_file.write_text(json.dumps({UID: 'private-token'}), encoding='utf-8')
    assert _credentials(str(secrets_file)) == {UID: 'private-token'}
    with pytest.raises(RuntimeError, match='outside the repository'):
        _credentials(str(Path(__file__).parents[1] / '.env.example'))
    secrets_file.write_text(json.dumps({UID: ''}), encoding='utf-8')
    with pytest.raises(RuntimeError, match='non-empty'):
        _credentials(str(secrets_file))
