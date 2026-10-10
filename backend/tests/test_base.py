from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.main import create_app

TOKEN = 'diagnostico-solo-pruebas-1234567890'


class Repository:
    def __init__(self, versions=None, fail=False):
        self.versions = versions if versions is not None else ['001', '002', '003', '004', '005', '006', '007', '008', '009']
        self.fail = fail
        self.calls = 0

    def schema_versions(self):
        self.calls += 1
        if self.fail:
            raise OperationalError('SELECT secreto', {}, Exception('password=NO_MOSTRAR'))
        return self.versions


def settings(**values):
    return Settings(_env_file=None, app_env='test', diagnostics_token=TOKEN, **values)


def test_live_does_not_query_database():
    repo = Repository(fail=True)
    with TestClient(create_app(settings(), repo)) as client:
        response = client.get('/health/live')
    assert response.status_code == 200
    assert response.json() == {'estado': 'vivo'}
    assert repo.calls == 0
    UUID(response.headers['X-Request-ID'])
    assert response.headers['Server-Timing'].startswith('app;dur=')
    assert response.headers['Cache-Control'] == 'no-store'


@pytest.mark.parametrize('token', [None, 'incorrecto'])
def test_ready_protected(token):
    repo = Repository()
    with TestClient(create_app(settings(), repo)) as client:
        response = client.get('/health/ready', headers={'X-Diagnostics-Token': token} if token else {})
    assert response.status_code == 401
    assert repo.calls == 0


def test_ready_version_009():
    with TestClient(create_app(settings(), Repository())) as client:
        assert client.get('/health/ready', headers={'X-Diagnostics-Token': TOKEN}).json() == {'estado': 'listo'}


@pytest.mark.parametrize('versions', [['001', '005'], ['001', '002', '003', '004'], ['001', '002', '003', '004', '005']])
def test_schema_mismatch(versions):
    with TestClient(create_app(settings(), Repository(versions))) as client:
        response = client.get('/health/ready', headers={'X-Diagnostics-Token': TOKEN})
    assert response.status_code == 503
    assert response.json()['codigo'] == 'ESQUEMA_NO_COMPATIBLE'


def test_database_error_does_not_leak():
    with TestClient(create_app(settings(), Repository(fail=True))) as client:
        response = client.get('/health/ready', headers={'X-Diagnostics-Token': TOKEN})
    assert response.status_code == 503
    assert 'NO_MOSTRAR' not in response.text
    assert 'SELECT' not in response.text
    assert response.headers['Retry-After'] == '5'


def test_business_routes_are_not_faked():
    with TestClient(create_app(settings(), Repository())) as client:
        response = client.post('/api/v1/iot/mensajes', json={})
    # La ruta de ingesta existe; una carga inválida se rechaza antes de
    # autenticar el dispositivo y nunca produce una respuesta simulada.
    assert response.status_code == 422
    assert set(response.json()) == {'codigo', 'mensaje', 'request_id', 'detalles'}


@pytest.mark.parametrize('path', ['/demo', '/demo.html', '/web/demo.html'])
def test_demo_uses_normal_authenticated_dashboard(path):
    with TestClient(create_app(settings(), Repository())) as client:
        response = client.get(path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers['location'] == '/dashboard?origen=simulado'


def test_safe_validation_and_internal_errors():
    app = create_app(settings(), Repository())

    class Input(BaseModel):
        value: int

    @app.post('/test-input')
    def test_input(body: Input):
        return body

    @app.get('/test-error')
    def test_error():
        raise RuntimeError('NO_MOSTRAR')

    @app.get('/api/v1/test-file.js')
    def api_path_with_static_extension():
        return {'token': 'still-private'}

    with TestClient(app) as client:
        response = client.post('/test-input', json={'value': 'NO_MOSTRAR'})
        assert response.status_code == 422
        assert 'NO_MOSTRAR' not in response.text
        assert response.json()['request_id'] == response.headers['X-Request-ID']
        malformed = client.post('/test-input', content='{', headers={'Content-Type': 'application/json'})
        assert malformed.status_code == 400
        failure = client.get('/test-error')
        assert failure.status_code == 500
        assert 'NO_MOSTRAR' not in failure.text
        assert client.get('/api/v1/test-file.js').headers['Cache-Control'] == 'no-store'


def test_no_credentials_in_settings_or_url():
    config = settings(db_password='a@:/password')
    assert 'a@:/password' not in repr(config)
    assert config.database_url().password == 'a@:/password'
    assert 'a@:/password' not in str(config.database_url())


def test_cors_and_invalid_configuration():
    with pytest.raises(ValidationError):
        settings(cors_origins=['*'])
    with pytest.raises(ValidationError):
        settings(db_port=70000)
    app = create_app(settings(cors_origins=['http://localhost:5173']), Repository())
    with TestClient(app) as client:
        good = client.get('/health/live', headers={'Origin': 'http://localhost:5173'})
        bad = client.get('/health/live', headers={'Origin': 'https://ajeno.invalid'})
    assert good.headers['access-control-allow-origin'] == 'http://localhost:5173'
    assert 'access-control-allow-origin' not in bad.headers


def test_pilot_docs_disabled():
    config = Settings(_env_file=None, app_env='pilot')
    with TestClient(create_app(config, Repository())) as client:
        assert client.get('/openapi.json').status_code == 404
        assert client.get('/docs').status_code == 404
