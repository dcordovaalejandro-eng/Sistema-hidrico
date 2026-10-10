"""Validate MQTT routes and relay envelopes through the authenticated HTTP IoT service."""
import json
import logging
import re
from dataclasses import dataclass

import httpx

from app.api.iot_models import IoTMessage


TOPIC = re.compile(r'^hidrico/v1/dispositivos/(?P<uid>[A-Z0-9][A-Z0-9._:-]{0,79})/(?P<kind>telemetria|estado)$')
SAFE_ERROR_CODE = re.compile(r'^[A-Z0-9_]{1,60}$')
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RoutedIoTMessage:
    topic_uid: str
    kind: str
    message: IoTMessage


def decode_mqtt_message(topic: str, payload: bytes | str) -> RoutedIoTMessage | None:
    """Return a validated envelope only when its topic and payload identities agree."""
    match = TOPIC.fullmatch(topic)
    if not match or len(payload) > 65536:
        return None
    try:
        message = IoTMessage.model_validate_json(payload)
    except Exception:
        return None
    if message.uid != match['uid'] or message.tipo != match['kind']:
        return None
    return RoutedIoTMessage(match['uid'], match['kind'], message)


def _rejection(message: IoTMessage, code: str, retryable: bool) -> dict:
    return {'schema_version': 1, 'uid': message.uid, 'boot_id': message.boot_id,
            'secuencia': message.secuencia, 'estado': 'rechazado',
            'codigo': code if isinstance(code, str) and SAFE_ERROR_CODE.fullmatch(code) else 'SOLICITUD_RECHAZADA',
            'reintentable': retryable}


def forward_to_http(message: IoTMessage, credential: str, http, api_url: str) -> dict:
    """Use the established device-authenticated API and return an app receipt."""
    response = http.post(f'{api_url.rstrip("/")}/api/v1/iot/mensajes',
                         json=message.model_dump(mode='json'),
                         headers={'Authorization': f'Bearer {credential}'})
    if response.status_code in (200, 201):
        try:
            receipt = response.json()
        except (ValueError, AttributeError) as exc:
            raise RuntimeError('IoT HTTP service returned an invalid application receipt') from exc
        if not isinstance(receipt, dict):
            raise RuntimeError('IoT HTTP service returned an invalid application receipt')
        if (receipt.get('schema_version') != 1 or receipt.get('uid') != message.uid or
                receipt.get('boot_id') != message.boot_id or receipt.get('secuencia') != message.secuencia or
                receipt.get('estado') not in ('persistido', 'duplicado') or
                not re.fullmatch(r'[1-9][0-9]{0,19}', str(receipt.get('mensaje_id', ''))) or
                not str(receipt.get('recibido_en', '')).endswith('Z')):
            raise RuntimeError('IoT HTTP service returned an invalid application receipt')
        return receipt

    if 400 <= response.status_code < 500:
        try:
            code = response.json().get('codigo', 'SOLICITUD_RECHAZADA')
        except (ValueError, AttributeError):
            code = 'SOLICITUD_RECHAZADA'
        return _rejection(message, code, response.status_code in (408, 425, 429))
    raise RuntimeError(f'transient IoT HTTP response: {response.status_code}')


def receipt_topic(uid: str) -> str:
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._:-]{0,79}', uid):
        raise ValueError('invalid device UID')
    return f'hidrico/v1/dispositivos/{uid}/recepcion'


class MqttIngressHandler:
    """Paho callbacks with broker ACK deferred until the receipt is PUBACKed."""

    def __init__(self, api_url: str, device_credentials: dict[str, str], http):
        self.api_url = api_url
        self.device_credentials = device_credentials
        self.http = http
        self.pending_inbound: dict[int, tuple[int, int]] = {}

    def on_message(self, mqtt_client, _userdata, incoming):
        if incoming.qos != 1:
            logger.warning('discarded MQTT message delivered below QoS 1')
            return
        routed = decode_mqtt_message(incoming.topic, incoming.payload)
        if routed is None:
            mqtt_client.ack(incoming.mid, incoming.qos)
            logger.warning('discarded invalid or uncorrelatable MQTT envelope')
            return
        credential = self.device_credentials.get(routed.topic_uid)
        if not credential:
            logger.error('missing MQTT device credential mapping')
            return
        try:
            receipt = forward_to_http(routed.message, credential, self.http, self.api_url)
            body = json.dumps(receipt, separators=(',', ':'), ensure_ascii=False)
            published = mqtt_client.publish(receipt_topic(routed.topic_uid), body, qos=1, retain=False)
            if published.rc != 0:
                logger.error('could not queue MQTT application receipt')
                return
            self.pending_inbound[published.mid] = (incoming.mid, incoming.qos)
        except (httpx.HTTPError, RuntimeError, ValueError):
            logger.warning('transient MQTT ingress failure; broker redelivery required')

    def on_publish(self, mqtt_client, _userdata, message_id, reason_code=None, _properties=None):
        inbound = self.pending_inbound.pop(message_id, None)
        if not inbound:
            return
        if getattr(reason_code, 'is_failure', False):
            logger.warning('application receipt was not confirmed; retaining broker delivery')
            return
        mqtt_client.ack(*inbound)
