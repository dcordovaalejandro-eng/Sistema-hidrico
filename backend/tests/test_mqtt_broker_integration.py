"""Optional real-broker integration; set HIDRICO_TEST_MOSQUITTO to the executable."""
import datetime as dt
import ipaddress
import json
import os
import queue
import socket
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from app.services.iot_mqtt import MqttIngressHandler


MOSQUITTO = os.environ.get('HIDRICO_TEST_MOSQUITTO')
pytestmark = pytest.mark.skipif(not MOSQUITTO, reason='set HIDRICO_TEST_MOSQUITTO to run local Mosquitto integration')
UID = 'HS-TEST-01'
BOOT = '01234567-89ab-cdef-0123-456789abcdef'
TELEMETRY_TOPIC = f'hidrico/v1/dispositivos/{UID}/telemetria'
RECEIPT_TOPIC = f'hidrico/v1/dispositivos/{UID}/recepcion'


def _certificate_files(folder: Path):
    now = dt.datetime.now(dt.timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Yaku local MQTT test CA')])
    ca_cert = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
               .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - dt.timedelta(minutes=1)).not_valid_after(now + dt.timedelta(days=2))
               .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
               .sign(ca_key, hashes.SHA256()))
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'localhost')])
    server_cert = (x509.CertificateBuilder().subject_name(server_name).issuer_name(ca_name)
                   .public_key(server_key.public_key()).serial_number(x509.random_serial_number())
                   .not_valid_before(now - dt.timedelta(minutes=1)).not_valid_after(now + dt.timedelta(days=2))
                   .add_extension(x509.SubjectAlternativeName([
                       x509.DNSName('localhost'), x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
                   .sign(ca_key, hashes.SHA256()))
    ca_path, cert_path, key_path = folder / 'ca.pem', folder / 'server.pem', folder / 'server.key'
    ca_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    cert_path.write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(server_key.private_bytes(serialization.Encoding.PEM,
                                                   serialization.PrivateFormat.TraditionalOpenSSL,
                                                   serialization.NoEncryption()))
    return ca_path, cert_path, key_path


def _free_port():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        return listener.getsockname()[1]


def _envelope():
    return json.dumps({'schema_version': 1, 'uid': UID, 'boot_id': BOOT,
                       'secuencia': '3', 'tipo': 'telemetria', 'capturado_en': None,
                       'reloj_valido': False, 'origen': 'real', 'lecturas': [{
                           'canal': 'nivel', 'magnitud': 'nivel_cm', 'valor': None,
                           'calidad': 'sin_dato', 'error_codigo': 'sensor_timeout',
                           'contador_epoch': None,
                       }]}).encode()


class CommitThenLostHttp:
    def __init__(self):
        self.calls = 0
        self.persisted = False
        self.called = threading.Event()

    def post(self, _url, **_kwargs):
        self.calls += 1
        self.called.set()
        if self.calls == 1:
            # Model a committed API transaction whose response was lost in transit.
            self.persisted = True
            raise httpx.ReadTimeout('simulated lost response after commit')
        assert self.persisted
        return SimpleNamespace(status_code=200, json=lambda: {
            'schema_version': 1, 'uid': UID, 'boot_id': BOOT, 'secuencia': '3',
            'estado': 'duplicado', 'mensaje_id': '42',
            'recibido_en': '2026-10-10T12:00:00.000Z',
        })


@pytest.fixture
def local_mosquitto(tmp_path):
    executable = Path(MOSQUITTO).resolve()
    assert executable.is_file()
    passwd_executable = executable.with_name('mosquitto_passwd.exe')
    assert passwd_executable.is_file()
    ca, cert, key = _certificate_files(tmp_path)
    password_file = tmp_path / 'passwords'
    subprocess.run([str(passwd_executable), '-b', '-c', str(password_file), 'ingress', 'bridge-secret'],
                   check=True, capture_output=True)
    subprocess.run([str(passwd_executable), '-b', str(password_file), 'device', 'device-secret'],
                   check=True, capture_output=True)
    acl = tmp_path / 'acl.conf'
    acl.write_text('\n'.join([
        'user ingress',
        'topic read hidrico/v1/dispositivos/+/telemetria',
        'topic read hidrico/v1/dispositivos/+/estado',
        'topic write hidrico/v1/dispositivos/+/recepcion',
        'user device',
        f'topic write hidrico/v1/dispositivos/{UID}/telemetria',
        f'topic read hidrico/v1/dispositivos/{UID}/recepcion',
    ]) + '\n', encoding='utf-8')
    port = _free_port()
    log_path = tmp_path / 'broker.log'
    config = tmp_path / 'mosquitto.conf'
    config.write_text('\n'.join([
        'per_listener_settings true',
        f'listener {port} 127.0.0.1',
        f'cafile {ca.as_posix()}',
        f'certfile {cert.as_posix()}',
        f'keyfile {key.as_posix()}',
        f'password_file {password_file.as_posix()}',
        f'acl_file {acl.as_posix()}',
        'allow_anonymous false',
        'persistence false',
        f'log_dest file {log_path.as_posix()}',
        'log_type error warning notice information',
    ]) + '\n', encoding='utf-8')
    with log_path.open('w', encoding='utf-8') as log:
        process = subprocess.Popen([str(executable), '-c', str(config)], stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                pytest.fail(f'local Mosquitto exited during startup: {log_path.read_text(encoding="utf-8")}')
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            pytest.fail('local Mosquitto did not open its loopback listener')
        yield {'host': 'localhost', 'port': port, 'ca': str(ca), 'log': log_path}
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def test_tls_acl_qos1_redelivery_and_application_receipt_after_commit(local_mosquitto):
    import paho.mqtt.client as mqtt

    broker = local_mosquitto
    receipt_queue = queue.Queue()
    receipt_subscribed = threading.Event()
    http = CommitThenLostHttp()
    handler = MqttIngressHandler('http://127.0.0.1:8000', {UID: 'device-api-token'}, http)

    device = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='test-device-hs-01',
                         clean_session=False, protocol=mqtt.MQTTv311)
    device.username_pw_set('device', 'device-secret')
    device.tls_set(ca_certs=broker['ca'], tls_version=__import__('ssl').PROTOCOL_TLS_CLIENT)
    device.on_message = lambda _client, _userdata, message: receipt_queue.put((message.topic, json.loads(message.payload)))
    device.on_subscribe = lambda *_args: receipt_subscribed.set()

    bridge = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='test-yaku-ingress',
                         clean_session=False, manual_ack=True, protocol=mqtt.MQTTv311)
    bridge.username_pw_set('ingress', 'bridge-secret')
    bridge.tls_set(ca_certs=broker['ca'], tls_version=__import__('ssl').PROTOCOL_TLS_CLIENT)
    bridge.on_connect = lambda client, _userdata, _flags, reason, _props: (
        client.subscribe([('hidrico/v1/dispositivos/+/telemetria', 1),
                          ('hidrico/v1/dispositivos/+/estado', 1)]) if not reason.is_failure else None)
    bridge.on_message = handler.on_message
    bridge.on_publish = handler.on_publish

    try:
        device.connect(broker['host'], broker['port'], keepalive=20)
        device.loop_start()
        sub_mid = device.subscribe(RECEIPT_TOPIC, qos=1)[1]
        assert receipt_subscribed.wait(5)

        bridge.connect(broker['host'], broker['port'], keepalive=20)
        bridge.loop_start()
        publish = device.publish(TELEMETRY_TOPIC, _envelope(), qos=1, retain=False)
        publish.wait_for_publish(5)
        assert http.called.wait(5) and http.calls == 1
        with pytest.raises(queue.Empty):
            receipt_queue.get(timeout=.5)

        # The consumer did not ACK the broker delivery after the lost HTTP response.
        bridge.disconnect()
        bridge.loop_stop()
        http.called.clear()
        bridge.connect(broker['host'], broker['port'], keepalive=20)
        bridge.loop_start()
        assert http.called.wait(8) and http.calls == 2
        topic, receipt = receipt_queue.get(timeout=5)
        assert topic == RECEIPT_TOPIC
        assert receipt['estado'] == 'duplicado'
        assert receipt['uid'] == UID and receipt['boot_id'] == BOOT and receipt['secuencia'] == '3'
        assert not handler.pending_inbound
    finally:
        device.disconnect()
        device.loop_stop()
        bridge.disconnect()
        bridge.loop_stop()
