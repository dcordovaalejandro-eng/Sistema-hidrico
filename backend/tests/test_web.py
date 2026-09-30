from fastapi.testclient import TestClient
from app.main import create_app
from test_base import Repository, settings
from contextlib import contextmanager
from app.api.auth import current_user
import app.api.admin as admin_api


def test_web_same_origin_and_email_links():
    with TestClient(create_app(settings(), Repository())) as client:
        root = client.get('/')
        assert root.status_code == 200
        assert 'Yaku Insight' in root.text
        assert root.headers['content-encoding'] == 'gzip'
        for path in ('/dashboard', '/dashboard/configuraciones'):
            response = client.get(path)
            assert response.status_code == 200
            assert 'dashboard-session.js' in response.text
        expected = {
            'verificar_email': 'Verificar correo',
            'recuperar_password': 'Restablecer contraseña',
            'invitacion': 'dashboard-session.js',
        }
        for path, text in expected.items():
            response = client.get('/web/' + path)
            assert response.status_code == 200 and text in response.text
            assert response.headers['cache-control'] == 'no-store'
        assert client.get('/portal.html').status_code == 404
        assert client.get('/web/portal.js').status_code == 404
        assert client.get('/auth-pages.js').status_code == 200
        assert client.get('/auth.css').status_code == 200
        assert client.get('/auth-pages.js').headers['cache-control'] == 'public, max-age=300'
        assert client.get('/assets/yaku-mark-derived.png').headers['cache-control'] == 'public, max-age=31536000, immutable'
        assert client.get('/web/%2e%2e/backend/.env').status_code == 404


def test_summary_scope_and_origin_validation(monkeypatch):
    called=[]
    class Scope:
        @contextmanager
        def scope(self,user,org,site):
            called.append((user,org,site))
            yield object()
    class Rows:
        def mappings(self): return self
        def all(self): return [{'sensor_id':1,'origen':'simulado','valor':None,'calidad':None}]
    def query(connection,sql,**params):
        assert params=={'site':2,'origin':'simulado'}
        assert 's.instalacion_id=:site' in sql and 'j.reloj_valido=TRUE' in sql
        return Rows()
    monkeypatch.setattr(admin_api,'admin',lambda request:Scope())
    monkeypatch.setattr(admin_api,'run',query)
    app=create_app(settings(),Repository())
    app.dependency_overrides[current_user]=lambda:{'id':7}
    with TestClient(app) as client:
        path='/api/v1/organizaciones/1/instalaciones/2/resumen'
        response=client.get(path+'?origen=simulado')
        assert response.status_code==200 and response.json()['datos'][0]['valor'] is None
        assert response.json()['datos'][0]['sensor_id']=='1'
        assert client.get(path+'?origen=otro').status_code==422
    assert called==[({'id':7},1,2)]
