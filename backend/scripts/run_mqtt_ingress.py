"""MQTT QoS 1 bridge. App receipts are published only after API commit."""
import json
import os
import ssl
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.services.iot_mqtt import MqttIngressHandler


def _required(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise RuntimeError(f'missing required setting: {name}')
    return value


def _api_url(value):
    parsed = urlparse(value)
    loopback = parsed.hostname in ('localhost', '127.0.0.1', '::1')
    if parsed.scheme != 'https' and not (parsed.scheme == 'http' and loopback):
        raise RuntimeError('IOT_INGRESS_API_URL must use HTTPS except for loopback development')
    if not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise RuntimeError('invalid IOT_INGRESS_API_URL')
    return value.rstrip('/')


def _credentials(path):
    file_path = Path(path).expanduser().resolve()
    repository = Path(__file__).resolve().parents[2]
    if file_path.is_relative_to(repository):
        raise RuntimeError('device credential map must be outside the repository')
    values = json.loads(file_path.read_text(encoding='utf-8'))
    if not isinstance(values, dict) or not values or any(
            not isinstance(uid, str) or not isinstance(secret, str) or not secret
            for uid, secret in values.items()):
        raise RuntimeError('device credential map must be a non-empty UID-to-secret object')
    return values


def main():
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError('install backend requirements to run the MQTT ingress worker') from exc

    host = _required('MQTT_INGRESS_HOST')
    port = int(os.environ.get('MQTT_INGRESS_PORT', '8883'))
    if not 1 <= port <= 65535:
        raise RuntimeError('MQTT_INGRESS_PORT out of range')
    username = _required('MQTT_INGRESS_USERNAME')
    password = _required('MQTT_INGRESS_PASSWORD')
    ca_file = Path(_required('MQTT_INGRESS_CA_FILE')).expanduser().resolve()
    if not ca_file.is_file():
        raise RuntimeError('MQTT_INGRESS_CA_FILE is not a file')
    api_url = _api_url(_required('IOT_INGRESS_API_URL'))
    device_credentials = _credentials(_required('IOT_DEVICE_CREDENTIALS_FILE'))

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id='yaku-iot-ingress-v1', clean_session=False,
                         manual_ack=True, protocol=mqtt.MQTTv311)
    client.username_pw_set(username, password)
    client.tls_set(ca_certs=str(ca_file), cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    http = httpx.Client(timeout=httpx.Timeout(10.0, connect=3.0), verify=True)
    handler = MqttIngressHandler(api_url, device_credentials, http)

    def on_connect(mqtt_client, _userdata, _flags, reason_code, _properties):
        if reason_code.is_failure:
            print('MQTT ingress connection rejected')
            return
        mqtt_client.subscribe([
            ('hidrico/v1/dispositivos/+/telemetria', 1),
            ('hidrico/v1/dispositivos/+/estado', 1),
        ])
        print('MQTT ingress connected over TLS; subscriptions active')

    client.on_connect = on_connect
    client.on_message = handler.on_message
    client.on_publish = handler.on_publish
    try:
        client.connect(host, port, keepalive=60)
        client.loop_forever()
    finally:
        http.close()


if __name__ == '__main__':
    main()
