import hashlib
import ipaddress
import json
import os
import socket
import subprocess
import time
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import make_url

from app.core.config import Settings
from app.core.security import token_hash
from app.main import create_app
from app.models.analytics import AnalyticsQuery
from app.repositories.analytics import AnalyticsRepository
from app.services.analytics.scheduled import process_installation, run_once
from app.services.iot_simulator import TelemetrySpool
from scripts.build_real_analytics_dataset import export as export_real_dataset


_native_postgres_enabled = os.environ.get('HIDRICO_TEST_NATIVE_POSTGRES') == '1'
_pglite_enabled = os.environ.get('HIDRICO_TEST_PGLITE') == '1'
pytestmark = [pytest.mark.integration,
              pytest.mark.skipif(not (_pglite_enabled or _native_postgres_enabled),
                                 reason='PGlite/native PostgreSQL isolated mode not enabled')]
ROOT = Path(__file__).resolve().parents[2]
WIRE_SERVER = ROOT / 'database' / 'supabase' / 'tests' / 'serve-postgres-wire.mjs'
TEST_NODE_MODULES = ROOT / 'database' / 'supabase' / 'tests' / 'node_modules'
JWT_SECRET = 'test-key-only-never-use-in-production-123456'


@pytest.fixture(scope='module')
def pgwire():
    if os.environ.get('HIDRICO_TEST_NATIVE_POSTGRES') == '1':
        dsn = os.environ.get('HIDRICO_TEST_NATIVE_DATABASE_URL', '')
        if not dsn:
            pytest.fail('Set HIDRICO_TEST_NATIVE_DATABASE_URL for the isolated native PostgreSQL suite.')
        url = make_url(dsn)
        host = (url.host or '').lower()
        try:
            loopback = host == 'localhost' or ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = False
        if url.drivername not in ('postgresql', 'postgresql+psycopg'):
            pytest.fail('Native integration requires a PostgreSQL DSN.')
        if not loopback or not (url.database or '').startswith('hidrico_luna_test_'):
            pytest.fail('Native integration is restricted to loopback and hidrico_luna_test_* databases.')
        yield dsn
        return

    assert (TEST_NODE_MODULES / '@electric-sql' / 'pglite-socket').exists(), (
        'Run npm ci in database/supabase/tests before the isolated PostgreSQL-wire suite.'
    )
    with socket.socket() as candidate:
        candidate.bind(('127.0.0.1', 0))
        port = candidate.getsockname()[1]
    env = {**os.environ, 'PGLITE_TEST_PORT': str(port)}
    server = subprocess.Popen(['node', str(WIRE_SERVER)], cwd=TEST_NODE_MODULES.parent.parent,
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(300):
            if server.poll() is not None:
                stderr = server.stderr.read().decode('utf-8', errors='replace')
                raise RuntimeError(f'PGlite wire server exited during startup: {stderr}')
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.1):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            raise TimeoutError('PGlite wire server did not accept local connections.')
        yield f'postgresql://postgres:postgres@127.0.0.1:{port}/postgres?sslmode=disable'
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


@pytest.fixture(scope='module')
def context(pgwire):
    config = Settings(_env_file=None, app_env='test',
                      database_dsn=pgwire,
                      jwt_secret=JWT_SECRET, auth_attempts=100)
    with TestClient(create_app(config)) as client:
        engine = client.app.state.auth.repository.engine
        database_errors = []
        @event.listens_for(engine, 'handle_error')
        def capture_database_error(error_context):
            error = error_context.original_exception
            database_errors.append((type(error).__name__, getattr(error, 'sqlstate', None),
                                    error_context.statement))
        yield client, engine, database_errors


def create_ingest_fixture(engine):
    uid = 'TEST-' + uuid4().hex[:20].upper()
    credential = 'local-test-secret-' + uuid4().hex
    with engine.begin() as connection:
        sector = connection.execute(text("SELECT id FROM sectores ORDER BY id LIMIT 1")).scalar_one()
        org = connection.execute(text("INSERT INTO organizaciones(nombre,tipo) VALUES(:name,'hogar') RETURNING id"),
                                 {'name': 'Test ' + uuid4().hex}).scalar_one()
        installation = connection.execute(text('''INSERT INTO instalaciones(organizacion_id,sector_id,nombre)
            VALUES(:org,:sector,'Fixture de ingesta') RETURNING id'''),
            {'org': org, 'sector': sector}).scalar_one()
        reservoir = connection.execute(text('''INSERT INTO reservorios(instalacion_id,nombre,capacidad_l,
            altura_util_cm,geometria_json) VALUES(:installation,'Tanque de prueba',1000,100,
            CAST(:geometry AS jsonb)) RETURNING id'''),
            {'installation': installation, 'geometry': '{"schema_version":1,"tipo":"seccion_constante"}'}).scalar_one()
        point = connection.execute(text('''INSERT INTO puntos_medicion(instalacion_id,reservorio_id,nombre,funcion)
            VALUES(:installation,:reservoir,'Nivel','nivel') RETURNING id'''),
            {'installation': installation, 'reservoir': reservoir}).scalar_one()
        connection.execute(text('''INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware)
            VALUES(:uid,'real',:credential,'test')'''), {'uid': uid, 'credential': credential})
        device = connection.execute(text('''INSERT INTO dispositivos_iot(instalacion_id,uid,credencial_ref,firmware,origen)
            VALUES(:installation,:uid,:credential,'test','real') RETURNING id'''),
            {'installation': installation, 'uid': uid, 'credential': credential}).scalar_one()
        sensor = connection.execute(text('''INSERT INTO sensores(instalacion_id,dispositivo_id,punto_id,canal,tipo)
            VALUES(:installation,:device,:point,'nivel','nivel') RETURNING id'''),
            {'installation': installation, 'device': device, 'point': point}).scalar_one()
        connection.execute(text('''INSERT INTO calibraciones_sensor(sensor_id,version,vigente_desde,parametros_json)
            VALUES(:sensor,1,'2026-01-01T00:00:00Z',CAST(:parameters AS jsonb))'''),
            {'sensor': sensor, 'parameters': '{"schema_version":1,"magnitud":"nivel_cm","minimo":0,"maximo":100}'})
    return {'uid': uid, 'credential': credential, 'device': device, 'sensor': sensor, 'point': point,
            'organization': org, 'installation': installation}


def create_simulated_device_fixture(engine):
    uid = 'SIM-' + uuid4().hex[:20].upper()
    credential = 'local-simulator-secret-' + uuid4().hex
    sensors = []
    with engine.begin() as connection:
        sector = connection.execute(text("SELECT id FROM sectores ORDER BY id LIMIT 1")).scalar_one()
        org = connection.execute(text("INSERT INTO organizaciones(nombre,tipo) VALUES(:name,'hogar') RETURNING id"),
                                 {'name': 'Simulator ' + uuid4().hex}).scalar_one()
        installation = connection.execute(text('''INSERT INTO instalaciones(organizacion_id,sector_id,nombre)
            VALUES(:org,:sector,'Simulador HidroSense') RETURNING id'''), {'org': org, 'sector': sector}).scalar_one()
        reservoir = connection.execute(text('''INSERT INTO reservorios(instalacion_id,nombre,capacidad_l,
            altura_util_cm,geometria_json) VALUES(:installation,'Simulado',1000,100,
            CAST(:geometry AS jsonb)) RETURNING id'''),
            {'installation': installation, 'geometry': '{"schema_version":1,"tipo":"seccion_constante"}'}).scalar_one()
        point = connection.execute(text('''INSERT INTO puntos_medicion(instalacion_id,reservorio_id,nombre,funcion)
            VALUES(:installation,:reservoir,'Lecturas simuladas','nivel') RETURNING id'''),
            {'installation': installation, 'reservoir': reservoir}).scalar_one()
        connection.execute(text('''INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware)
            VALUES(:uid,'simulado',:credential,'simulator-test')'''), {'uid': uid, 'credential': credential})
        device = connection.execute(text('''INSERT INTO dispositivos_iot(instalacion_id,uid,credencial_ref,firmware,origen)
            VALUES(:installation,:uid,:credential,'simulator-test','simulado') RETURNING id'''),
            {'installation': installation, 'uid': uid, 'credential': credential}).scalar_one()
        calibration = {
            'caudal': ('caudal_lmin', 0, 100), 'nivel': ('nivel_cm', 0, 100),
            'presion': ('presion_kpa', 0, 1000), 'ph': ('ph', 0, 14),
            'turbidez': ('turbidez_ntu', 0, 1000),
        }
        for channel, (magnitude, minimum, maximum) in calibration.items():
            sensor = connection.execute(text('''INSERT INTO sensores(instalacion_id,dispositivo_id,punto_id,canal,tipo)
                VALUES(:installation,:device,:point,:channel,:kind) RETURNING id'''),
                {'installation': installation, 'device': device, 'point': point,
                 'channel': channel, 'kind': channel}).scalar_one()
            params = json.dumps({'schema_version': 1, 'magnitud': magnitude,
                                 'minimo': minimum, 'maximo': maximum})
            connection.execute(text('''INSERT INTO calibraciones_sensor(sensor_id,version,vigente_desde,parametros_json)
                VALUES(:sensor,1,'2026-01-01T00:00:00Z',CAST(:parameters AS jsonb))'''),
                {'sensor': sensor, 'parameters': params})
            sensors.append(sensor)
    return {'uid': uid, 'credential': credential, 'device': device, 'sensors': sensors,
            'organization': org, 'installation': installation}


def payload(uid, *, sequence='0', value=25.5, origin='real', channel='nivel'):
    return {
        'schema_version': 1,
        'uid': uid,
        'boot_id': '9c1f9a9c-8260-4f7e-94cc-8e18dc1ac55b',
        'secuencia': sequence,
        'tipo': 'telemetria',
        'capturado_en': '2026-10-09T10:20:30.123Z',
        'reloj_valido': True,
        'origen': origin,
        'lecturas': [{'canal': channel, 'magnitud': 'nivel_cm', 'valor': value, 'calidad': 'valida'}],
    }


def post(client, body, token):
    return client.post('/api/v1/iot/mensajes', json=body,
                       headers={'Authorization': f'Bearer {token}'})


def test_persists_calibrated_reading_and_deduplicates_identical_retries(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    body = payload(fixture['uid'])
    first = post(client, body, fixture['credential'])
    assert first.status_code == 201, f'{first.text}; PostgreSQL errors={errors}'
    assert first.json()['estado'] == 'persistido'
    retry = post(client, body, fixture['credential'])
    assert retry.status_code == 200, retry.text
    assert retry.json()['estado'] == 'duplicado'
    assert retry.json()['mensaje_id'] == first.json()['mensaje_id']
    with engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM mensajes_iot WHERE dispositivo_id=:id'),
                                  {'id': fixture['device']}).scalar_one() == 1
        reading = connection.execute(text('''SELECT calibracion_id,valor FROM mediciones
            WHERE dispositivo_id=:id'''), {'id': fixture['device']}).one()
        assert reading.calibracion_id is not None
        assert float(reading.valor) == 25.5


def test_analytics_excludes_reading_until_receipt_time(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    response = post(client, payload(fixture['uid']), fixture['credential'])
    assert response.status_code == 201, f'{response.text}; PostgreSQL errors={errors}'
    with engine.connect() as connection:
        received = connection.execute(text('''SELECT recibido_en FROM mensajes_iot
            WHERE dispositivo_id=:id'''), {'id': fixture['device']}).scalar_one()
        received = received.replace(tzinfo=timezone.utc)
        query = AnalyticsQuery(instalacion_id=fixture['installation'],
                               desde=datetime(2026, 10, 9, tzinfo=timezone.utc),
                               hasta=received - timedelta(milliseconds=1), origen='real')
        repo = AnalyticsRepository(connection)
        assert repo.dataset(query) == []
        rows = repo.dataset(query.model_copy(update={'hasta': received + timedelta(seconds=1)}))
        assert len(rows) == 1
        assert rows[0]['available_at'].replace(tzinfo=timezone.utc) == received


def test_rejects_credential_origin_conflict_and_conflicting_retry(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    body = payload(fixture['uid'])
    assert post(client, body, 'incorrect-secret').status_code == 401
    assert post(client, payload(fixture['uid'], origin='simulado'), fixture['credential']).status_code == 409
    response = post(client, body, fixture['credential'])
    assert response.status_code == 201, f'{response.text}; PostgreSQL errors={errors}'
    conflict = post(client, payload(fixture['uid'], value=26), fixture['credential'])
    assert conflict.status_code == 409
    assert conflict.json()['codigo'] == 'CLAVE_IOT_CONFLICTIVA'
    with engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM mensajes_iot WHERE dispositivo_id=:id'),
                                  {'id': fixture['device']}).scalar_one() == 1


def test_rejected_sensor_message_rolls_back_envelope_and_measurement(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    before = None
    with engine.connect() as connection:
        before = connection.execute(text('SELECT count(*) FROM mensajes_iot')).scalar_one()
    response = post(client, payload(fixture['uid'], channel='unconfigured'), fixture['credential'])
    assert response.status_code == 422, f'{response.text}; PostgreSQL errors={errors}'
    with engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM mensajes_iot')).scalar_one() == before
        assert connection.execute(text('SELECT count(*) FROM mediciones WHERE dispositivo_id=:id'),
                                  {'id': fixture['device']}).scalar_one() == 0


def test_disabled_monitoring_keeps_diagnostics_but_excludes_analytics_and_audits(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    email = f'{uuid4().hex}@example.com'
    password = 'Password-monitoring-123456'
    registered = client.post('/api/v1/auth/registro', json={
        'nombre': 'Operador de prueba', 'email': email, 'password': password,
    })
    assert registered.status_code == 201, registered.text
    user_id = int(registered.json()['id'])
    session = client.post('/api/v1/auth/android/login', json={'email': email, 'password': password})
    assert session.status_code == 200, session.text
    with engine.begin() as connection:
        connection.execute(text('''INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
            SELECT :user,:org,id FROM roles WHERE codigo='administrador' '''),
            {'user': user_id, 'org': fixture['organization']})
    headers = {'Authorization': f"Bearer {session.json()['access_token']}"}
    route = (f"/api/v1/organizaciones/{fixture['organization']}/instalaciones/"
             f"{fixture['installation']}/sensores/{fixture['sensor']}/monitoreo")
    disabled = client.patch(route, headers=headers, json={
        'habilitado': False, 'motivo': 'Sensor fuera de servicio para diagnóstico', 'confirmado': True,
    })
    assert disabled.status_code == 200, f'{disabled.text}; PostgreSQL errors={errors}'
    assert disabled.json() == {'id': str(fixture['sensor']), 'monitoreo_habilitado': False, 'cambio': True}

    response = post(client, payload(fixture['uid']), fixture['credential'])
    assert response.status_code == 201, f'{response.text}; PostgreSQL errors={errors}'
    with engine.begin() as connection:
        diagnostic = connection.execute(text('''SELECT monitoreo_habilitado_en_captura FROM mediciones
            WHERE sensor_id=:id'''), {'id': fixture['sensor']}).scalar_one()
        assert diagnostic is False
        audit_row = connection.execute(text('''SELECT detalle_json FROM auditoria
            WHERE usuario_id=:user AND entidad='sensores' AND entidad_id=:sensor
            AND accion='sensor.monitoreo_actualizado' ORDER BY id DESC LIMIT 1'''),
            {'user': user_id, 'sensor': str(fixture['sensor'])}).scalar_one()
        audit_detail = audit_row if isinstance(audit_row, dict) else __import__('json').loads(audit_row)
        assert audit_detail == {'schema_version': 1, 'motivo': 'Sensor fuera de servicio para diagnóstico',
                                'confirmado': True, 'monitoreo_anterior': True, 'monitoreo_nuevo': False}
    reenabled = client.patch(route, headers=headers, json={
        'habilitado': True, 'motivo': 'Prueba completada y sensor verificado', 'confirmado': True,
    })
    assert reenabled.status_code == 200, reenabled.text
    query = AnalyticsQuery(instalacion_id=fixture['installation'],
            desde=datetime(2026, 10, 9, 9, tzinfo=timezone.utc),
            hasta=datetime(2026, 10, 9, 11, tzinfo=timezone.utc), origen='real')
    with engine.begin() as connection:
        assert AnalyticsRepository(connection).dataset(query) == []

    invalid = client.patch(route, headers=headers, json={
        'habilitado': True, 'motivo': 'Reactivación solicitada', 'confirmado': False,
    })
    assert invalid.status_code == 422


def test_calibration_requires_traceability_and_records_actor_result_and_due_date(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    email = f'{uuid4().hex}@example.com'
    password = 'Password-calibration-123456'
    registered = client.post('/api/v1/auth/registro', json={
        'nombre': 'Responsable de calibracion', 'email': email, 'password': password,
    })
    assert registered.status_code == 201, registered.text
    user_id = int(registered.json()['id'])
    session = client.post('/api/v1/auth/android/login', json={'email': email, 'password': password})
    assert session.status_code == 200, session.text
    with engine.begin() as connection:
        connection.execute(text('''INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
            SELECT :user,:org,id FROM roles WHERE codigo='administrador' '''),
            {'user': user_id, 'org': fixture['organization']})
        connection.execute(text('''UPDATE calibraciones_sensor SET vigente_hasta='2027-01-01T00:00:00Z'
            WHERE sensor_id=:sensor'''), {'sensor': fixture['sensor']})
    headers = {'Authorization': f"Bearer {session.json()['access_token']}"}
    route = (f"/api/v1/organizaciones/{fixture['organization']}/instalaciones/"
             f"{fixture['installation']}/sensores/{fixture['sensor']}/calibraciones")
    base = {'vigente_desde': '2027-01-01T00:00:00.000Z', 'vigente_hasta': None,
            'parametros': {'schema_version': 1, 'magnitud': 'nivel_cm', 'factor': 1,
                           'offset': 0, 'minimo': 0, 'maximo': 100, 'incertidumbre': 0.5}}
    missing = client.post(route, headers=headers, json=base)
    assert missing.status_code == 422
    invalid_due = {**base, 'parametros': {**base['parametros'], 'trazabilidad': {
        'metodo': 'Comparacion con patron', 'patron_referencia': 'STD-LEVEL-1',
        'proxima_calibracion': '2026-12-31'}}}
    assert client.post(route, headers=headers, json=invalid_due).status_code == 422
    body = {**base, 'parametros': {**base['parametros'], 'trazabilidad': {
        'metodo': 'Comparacion con patron', 'patron_referencia': 'STD-LEVEL-1',
        'proxima_calibracion': '2027-07-01'}}}
    response = client.post(route, headers=headers, json=body)
    assert response.status_code == 201, f'{response.text}; PostgreSQL errors={errors}'
    trace = response.json()['parametros']['trazabilidad']
    assert trace['metodo'] == 'Comparacion con patron'
    assert trace['patron_referencia'] == 'STD-LEVEL-1'
    assert trace['proxima_calibracion'] == '2027-07-01'
    assert trace['responsable_usuario_id'] == str(user_id)
    assert trace['resultado'] == 'registrada_no_verificada'
    assert trace['registrada_en_utc'].endswith('Z')
    with engine.begin() as connection:
        audit_row = connection.execute(text('''SELECT detalle_json FROM auditoria WHERE usuario_id=:user
            AND accion='calibracion_creada' ORDER BY id DESC LIMIT 1'''), {'user': user_id}).scalar_one()
        audit_detail = audit_row if isinstance(audit_row, dict) else json.loads(audit_row)
    assert audit_detail == {'schema_version': 1, 'version': 2, 'metodo': 'Comparacion con patron',
                            'patron_referencia': 'STD-LEVEL-1', 'resultado': 'registrada_no_verificada',
                            'proxima_calibracion': '2027-07-01'}


def test_incident_feedback_is_append_only_scoped_and_keeps_alert_unchanged(context):
    client, engine, errors = context
    fixture = create_ingest_fixture(engine)
    email = f'{uuid4().hex}@example.com'
    password = 'Password-feedback-123456'
    registered = client.post('/api/v1/auth/registro', json={
        'nombre': 'Usuario de evaluación', 'email': email, 'password': password,
    })
    assert registered.status_code == 201, registered.text
    user_id = int(registered.json()['id'])
    session = client.post('/api/v1/auth/android/login', json={'email': email, 'password': password})
    assert session.status_code == 200, session.text
    with engine.begin() as connection:
        connection.execute(text('''INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
            SELECT :user,:org,id FROM roles WHERE codigo='lector' '''),
            {'user': user_id, 'org': fixture['organization']})
        alert_id = connection.execute(text('''INSERT INTO alertas
            (instalacion_id,nivel,mensaje,dedup_key,tipo,origen,evidencia_json)
            VALUES(:installation,'preventiva','Fixture de evaluación',:key,'nivel_bajo','real','{}'::jsonb)
            RETURNING id'''), {'installation': fixture['installation'], 'key': 'feedback-' + uuid4().hex}).scalar_one()
    headers = {'Authorization': f"Bearer {session.json()['access_token']}"}
    route = (f"/api/v1/analytics/incidents/{alert_id}/feedback?instalacion_id="
             f"{fixture['installation']}&origen=real")
    first = client.post(route, headers=headers, json={
        'etiqueta': 'fuga_confirmada', 'evidencia': {'nota': 'Descenso persiste tras cierre local'},
    })
    assert first.status_code == 201, f'{first.text}; PostgreSQL errors={errors}'
    second = client.post(route, headers=headers, json={'etiqueta': 'uso_normal'})
    assert second.status_code == 201, second.text
    history = client.get(route, headers=headers)
    assert history.status_code == 200, history.text
    assert [item['etiqueta'] for item in history.json()['datos']] == ['fuga_confirmada','uso_normal']
    assert history.json()['datos'][0]['evidencia'] == {'nota': 'Descenso persiste tras cierre local'}
    with engine.connect() as connection:
        original = connection.execute(text('''SELECT estado,evidencia_json FROM alertas WHERE id=:id'''),
                                      {'id': alert_id}).one()
        assert original.estado == 'abierta'
        assert original.evidencia_json == {}
        assert connection.execute(text('SELECT count(*) FROM retroalimentacion_alertas WHERE alerta_id=:id'),
                                  {'id': alert_id}).scalar_one() == 2

    outsider_email = f'{uuid4().hex}@example.com'
    client.post('/api/v1/auth/registro', json={
        'nombre': 'Sin acceso', 'email': outsider_email, 'password': password,
    })
    outsider = client.post('/api/v1/auth/android/login', json={'email': outsider_email, 'password': password})
    denied = client.get(route, headers={'Authorization': f"Bearer {outsider.json()['access_token']}"})
    assert denied.status_code == 404


class Mailbox:
    def __init__(self):
        self.messages = []

    def ensure(self):
        pass

    def send(self, email, purpose, token):
        self.messages.append((email, purpose, token))

    def token(self, email, purpose):
        return next(value for to, kind, value in reversed(self.messages)
                    if to == email and kind == purpose)


def test_account_recovery_is_generic_single_use_hashed_and_revokes_sessions(context):
    client, engine, _ = context
    mailbox = Mailbox()
    client.app.state.mailer = mailbox
    email = f'{uuid4().hex}@example.com'
    password = 'Password-test-123456'
    registered = client.post('/api/v1/auth/registro', json={
        'nombre': 'Usuario PostgreSQL', 'email': email, 'password': password,
    })
    assert registered.status_code == 201, registered.text
    user_id = registered.json()['id']

    first_session = client.post('/api/v1/auth/android/login', json={'email': email, 'password': password})
    second_session = client.post('/api/v1/auth/android/login', json={'email': email, 'password': password})
    assert first_session.status_code == second_session.status_code == 200

    unknown = client.post('/api/v1/auth/solicitar-recuperacion', json={'email': 'unknown@example.com'})
    requested = client.post('/api/v1/auth/solicitar-recuperacion', json={'email': email.upper()})
    assert unknown.status_code == requested.status_code == 202
    assert len(mailbox.messages) == 1
    token = mailbox.token(email, 'recuperar_password')
    with engine.connect() as connection:
        saved_hash = connection.execute(text('''SELECT token_hash FROM desafios_cuenta
            WHERE usuario_id=:uid AND proposito='recuperar_password' ORDER BY id DESC LIMIT 1'''),
            {'uid': user_id}).scalar_one()
    assert bytes(saved_hash) == token_hash(token)

    wrong_purpose = client.post('/api/v1/auth/verificar-email', json={'token': token})
    assert wrong_purpose.status_code == 409
    new_password = 'Password-recovered-654321'
    recovered = client.post('/api/v1/auth/recuperar', json={
        'token': token, 'password_nueva': new_password,
    })
    assert recovered.status_code == 204, recovered.text

    for session in (first_session.json(), second_session.json()):
        profile = client.get('/api/v1/perfil', headers={
            'Authorization': f"Bearer {session['access_token']}",
        })
        assert profile.status_code == 401
    assert client.post('/api/v1/auth/android/login', json={'email': email, 'password': password}).status_code == 401
    assert client.post('/api/v1/auth/android/login', json={'email': email, 'password': new_password}).status_code == 200
    replay = client.post('/api/v1/auth/recuperar', json={
        'token': token, 'password_nueva': 'Password-replay-654321',
    })
    assert replay.status_code == 409


def test_authorized_physical_export_is_scoped_and_keeps_receipt_time(tmp_path, context):
    client, engine, _ = context
    fixture = create_ingest_fixture(engine)
    other = create_ingest_fixture(engine)
    now = datetime.now(timezone.utc)
    start = now.replace(hour=5, minute=0, second=0, microsecond=0) - timedelta(days=1)
    end = start + timedelta(days=1)
    captured = start + timedelta(hours=1)
    body = payload(fixture['uid'], value=25.5)
    body['capturado_en'] = captured.isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    received = post(client, body, fixture['credential'])
    assert received.status_code == 201, received.text
    other_body = payload(other['uid'], value=78)
    other_body['capturado_en'] = body['capturado_en']
    assert post(client, other_body, other['credential']).status_code == 201

    authorization_ref = 'owner-consent:test-case-001'
    target = tmp_path / 'physical-dataset'
    with engine.connect() as connection:
        connection.commit()
        with connection.begin():
            connection.exec_driver_sql('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            manifest = export_real_dataset(
                connection, organization_id=fixture['organization'],
                installation_id=fixture['installation'], start=start, end=end,
                snapshot=now + timedelta(minutes=5), authorization_ref=authorization_ref,
                output=target, cadence_seconds=3600,
                granularities=('hora', 'dia'))

    assert manifest['origen'] == 'real'
    assert manifest['source_kind'] == 'postgresql_mediciones'
    assert manifest['feature_availability'] == 'available_at_as_of_origin'
    assert manifest['source']['sensor_id'] is None
    assert manifest['source']['authorization_reference_sha256'] != authorization_ref
    assert authorization_ref not in (target / 'manifest.json').read_text(encoding='utf-8')
    aggregates = [__import__('json').loads(line) for line in (target / 'agregados.jsonl').read_text(encoding='utf-8').splitlines()]
    hourly = next(row for row in aggregates if row['granularidad'] == 'hora' and row['valor'] is not None)
    assert hourly['origen'] == 'real' and hourly['calidad'] == 'completo'
    assert hourly['sensor_id'] == str(fixture['sensor'])
    assert {row['sensor_id'] for row in aggregates} == {str(fixture['sensor'])}
    assert datetime.fromisoformat(hourly['disponible_en'].replace('Z', '+00:00')) >= now - timedelta(seconds=5)
    for name, metadata in manifest['files'].items():
        payload_bytes = (target / name).read_bytes()
        assert len(payload_bytes) == metadata['bytes']
        assert hashlib.sha256(payload_bytes).hexdigest() == metadata['sha256']


def test_persistent_hydrosense_simulator_retries_lost_commit_ack_without_duplicate(context, tmp_path):
    from urllib.error import URLError

    client, engine, _ = context
    fixture = create_simulated_device_fixture(engine)
    spool = TelemetrySpool(tmp_path / 'simulator.sqlite', fixture['uid'])
    message = spool.enqueue()
    lost_response = True

    class ClientResponse:
        def __init__(self, response):
            self.status = response.status_code
            self.body = response.content

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, size=-1):
            return self.body if size < 0 else self.body[:size]

    def adapter(request, *, timeout, context):
        nonlocal lost_response
        api_response = client.post('/api/v1/iot/mensajes', content=request.data,
                                   headers={'Authorization': request.get_header('Authorization'),
                                            'Content-Type': request.get_header('Content-type')})
        if lost_response:
            lost_response = False
            raise URLError('simulated connection loss after server commit')
        return ClientResponse(api_response)

    endpoint = 'https://local-simulator.test/api/v1/iot/mensajes'
    assert spool.flush(endpoint, fixture['credential'], opener=adapter) == 0
    assert spool.pending()[0][1] == message
    assert spool.flush(endpoint, fixture['credential'], opener=adapter) == 1
    assert spool.pending() == []
    with engine.connect() as connection:
        message_count = connection.execute(text('SELECT COUNT(*) FROM mensajes_iot WHERE dispositivo_id=:device'),
                                           {'device': fixture['device']}).scalar_one()
        reading_count = connection.execute(text('''SELECT COUNT(*) FROM mediciones m
            JOIN mensajes_iot i ON i.id=m.mensaje_id WHERE i.dispositivo_id=:device'''),
                                           {'device': fixture['device']}).scalar_one()
        origin = connection.execute(text('SELECT origen FROM dispositivos_iot WHERE id=:device'),
                                    {'device': fixture['device']}).scalar_one()
    assert message_count == 1
    assert reading_count == 5
    assert origin == 'simulado' and message['origen'] == 'simulado'
    spool.close()


@pytest.mark.skipif(not _native_postgres_enabled,
                    reason='Advisory-lock worker integration requires multi-connection PostgreSQL')
def test_scheduled_analytics_reads_real_postgres_data_and_is_idempotent(context):
    _, engine, _ = context
    fixture = create_ingest_fixture(engine)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=150)
    with engine.begin() as connection:
        for index in range(150):
            interval_start = (start + timedelta(hours=index)).replace(tzinfo=None)
            volume = 300 if index >= 147 else 100
            connection.execute(text('''INSERT INTO consumo_historico
                (punto_id,inicio_utc,fin_utc,granularidad,volumen_l,cobertura,calidad,
                 metodo,version_calculo,origen,actualizado_en)
                VALUES (:point,:start,:end,'hora',:volume,1,'completo','totalizador','worker-test','real',:end)'''),
                {'point': fixture['point'], 'start': interval_start,
                 'end': interval_start + timedelta(hours=1), 'volume': volume})

    first = run_once(engine, end)
    second = run_once(engine, end)
    assert first['estado'] == second['estado'] == 'completado'
    assert first['procesadas'] == second['procesadas'] == 1
    with engine.connect() as connection:
        executions = connection.execute(text('''SELECT COUNT(*) FROM analytics_ejecuciones
            WHERE instalacion_id=:installation AND origen='real' '''),
            {'installation': fixture['installation']}).scalar_one()
        alerts = connection.execute(text('''SELECT COUNT(*) FROM alertas_predictivas
            WHERE instalacion_id=:installation AND origen='real' '''),
            {'installation': fixture['installation']}).scalar_one()
        payload = connection.execute(text('''SELECT resultado_json FROM analytics_ejecuciones
            WHERE instalacion_id=:installation AND origen='real' '''),
            {'installation': fixture['installation']}).scalar_one()
    result = payload if isinstance(payload, dict) else json.loads(payload)
    assert executions == 1 and alerts >= 1
    assert result['origen'] == 'real' and result['predicciones']


def test_aggregate_revisions_and_installation_worker_respect_availability(context):
    _, engine, _ = context
    fixture = create_ingest_fixture(engine)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=150)
    with engine.begin() as connection:
        for index in range(150):
            stamp = (start + timedelta(hours=index)).replace(tzinfo=None)
            connection.execute(text('''INSERT INTO consumo_historico
                (punto_id,inicio_utc,fin_utc,granularidad,volumen_l,cobertura,calidad,
                 metodo,version_calculo,origen,actualizado_en)
                VALUES (:point,:start,:end,'hora',100,1,'completo','totalizador',
                        'availability-test','real',:end)'''),
                {'point': fixture['point'], 'start': stamp, 'end': stamp + timedelta(hours=1)})
    query = AnalyticsQuery(instalacion_id=fixture['installation'], desde=start, hasta=end, origen='real')
    installation = {'id': fixture['installation'], 'zona_horaria': 'America/Lima'}
    with engine.begin() as connection:
        repo = AnalyticsRepository(connection)
        rows = repo.dataset(query)
        assert len(rows) == 150
        assert rows[-1]['available_at'].replace(tzinfo=timezone.utc) == end
        assert process_installation(connection, installation, end)
        assert process_installation(connection, installation, end)
        records = connection.execute(text('''SELECT resultado_json FROM analytics_ejecuciones
            WHERE instalacion_id=:id'''), {'id': fixture['installation']}).scalars().all()
        assert len(records) == 1
        result = records[0] if isinstance(records[0], dict) else json.loads(records[0])
        assert result['predicciones']
    # An actual UPDATE invokes the schema trigger; no manual availability override.
    with engine.begin() as connection:
        updated = connection.execute(text('''UPDATE consumo_historico SET volumen_l=900
            WHERE punto_id=:point AND inicio_utc=:stamp RETURNING actualizado_en'''),
            {'point': fixture['point'], 'stamp': (end - timedelta(hours=1)).replace(tzinfo=None)}).scalar_one()
    with engine.connect() as connection:
        repo = AnalyticsRepository(connection)
        assert len(repo.dataset(query)) == 149  # Cannot expose the revised value to the older cutoff.
        after = query.model_copy(update={'hasta': updated.replace(tzinfo=timezone.utc) + timedelta(seconds=1)})
        rows = repo.dataset(after)
        assert len(rows) == 150
        assert float(rows[-1]['valor']) == 900
        assert rows[-1]['available_at'] == updated
