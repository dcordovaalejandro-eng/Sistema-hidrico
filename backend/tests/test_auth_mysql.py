import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.security import token_hash
from app.main import create_app
from app.repositories.database import create_database_engine

pytestmark = [pytest.mark.integration,
              pytest.mark.skipif(os.environ.get('HIDRICO_TEST_AUTH')!='1',reason='MySQL auth aislado no habilitado')]
PASSWORD='Password-test-123456'
ORIGIN='https://frontend.test'
KEY='clave-solo-test-local-aleatoria-simulada-1234567890'


@pytest.fixture
def context():
    database=os.environ['HIDRICO_TEST_AUTH_DATABASE']
    port=int(os.environ['HIDRICO_TEST_PORT'])
    assert database.startswith('hidrico_h8_') and port!=3306
    config=Settings(_env_file=None,app_env='test',db_port=port,db_name=database,
                    db_user='root',db_password='',jwt_secret=KEY,
                    cors_origins=[ORIGIN],auth_attempts=100)
    engine=create_database_engine(config)
    with TestClient(create_app(config),base_url='https://api.test', client=(uuid4().hex,50000)) as client:
        yield client,engine,config
    engine.dispose()


def account(client):
    email=f'{uuid4().hex}@example.com'
    response=client.post('/api/v1/auth/registro',json={'nombre':'Prueba','email':email,'password':PASSWORD})
    assert response.status_code==201, response.text
    return response.json(),email


def login(client,email,password=PASSWORD,kind='android'):
    response=client.post(f'/api/v1/auth/{kind}/login',json={'email':email,'password':password},
                         headers={'Origin':ORIGIN} if kind=='web' else {})
    assert response.status_code==200,response.text
    return response.json()


def headers(session):
    return {'Authorization':'Bearer '+session['access_token']}


def sql(engine,query,**params):
    with engine.begin() as c:
        return c.execute(text(query),params)


def test_register_hash_duplicate_and_validation(context):
    client,engine,_=context
    user,email=account(client)
    assert user['email_verificado'] is False
    encoded=sql(engine,'SELECT password_hash FROM usuarios WHERE id=:id',id=user['id']).scalar_one()
    assert encoded.startswith('$argon2id$') and PASSWORD not in encoded
    duplicate=client.post('/api/v1/auth/registro',json={'nombre':'Otro','email':email.upper(),'password':PASSWORD})
    assert duplicate.status_code==409
    assert client.post('/api/v1/auth/registro',json={'nombre':'','email':'invalido','password':'short'}).status_code==422


def test_login_profile_logout(context):
    client,engine,_=context
    user,email=account(client)
    session=login(client,email)
    assert client.get('/api/v1/perfil',headers=headers(session)).json()['id']==user['id']
    assert client.get('/api/v1/organizaciones',headers=headers(session)).json()['datos']==[]
    assert client.patch('/api/v1/perfil',headers=headers(session),json={'nombre':'Actualizado'}).json()['nombre']=='Actualizado'
    assert client.post('/api/v1/auth/logout',headers=headers(session)).status_code==204
    assert client.get('/api/v1/perfil',headers=headers(session)).status_code==401
    assert client.post('/api/v1/auth/android/refresh',json={'refresh_token':session['refresh_token']}).status_code==401
    assert sql(engine,"SELECT COUNT(*) FROM auditoria WHERE usuario_id=:id AND accion='logout'",id=user['id']).scalar_one()==1


def test_wrong_password_disabled_and_expired(context):
    client,engine,_=context
    user,email=account(client)
    wrong=client.post('/api/v1/auth/android/login',json={'email':email,'password':'incorrecta'})
    assert wrong.status_code==401 and 'incorrecta' not in wrong.text
    session=login(client,email)
    sql(engine,'UPDATE usuarios SET activo=FALSE WHERE id=:id',id=user['id'])
    assert client.get('/api/v1/perfil',headers=headers(session)).status_code==401
    assert client.post('/api/v1/auth/android/refresh',json={'refresh_token':session['refresh_token']}).status_code==401


def test_refresh_rotation_and_replay_revokes_family(context):
    client,engine,_=context
    _,email=account(client)
    first=login(client,email)
    response=client.post('/api/v1/auth/android/refresh',json={'refresh_token':first['refresh_token']})
    assert response.status_code==200,response.text
    second=response.json()
    assert first['refresh_token']!=second['refresh_token']
    stored=sql(engine,'SELECT token_hash FROM renovaciones_sesion WHERE token_hash=:hash',hash=token_hash(first['refresh_token'])).scalar_one()
    assert stored==token_hash(first['refresh_token'])
    assert client.post('/api/v1/auth/android/refresh',json={'refresh_token':first['refresh_token']}).status_code==401
    assert client.get('/api/v1/perfil',headers=headers(second)).status_code==401


def test_password_revokes_all_sessions(context):
    client,_,_=context
    _,email=account(client)
    a=login(client,email); b=login(client,email)
    wrong=client.post('/api/v1/perfil/password',headers=headers(a),json={'password_actual':'incorrecta','password_nueva':'Nueva-password-123'})
    assert wrong.status_code==401
    result=client.post('/api/v1/perfil/password',headers=headers(a),json={'password_actual':PASSWORD,'password_nueva':'Nueva-password-123'})
    assert result.status_code==204,result.text
    for session in (a,b):
        assert client.get('/api/v1/perfil',headers=headers(session)).status_code==401
    login(client,email,'Nueva-password-123')


def test_web_cookies_origin_csrf_and_client_separation(context):
    client,_,_=context
    _,email=account(client)
    denied=client.post('/api/v1/auth/web/login',json={'email':email,'password':PASSWORD})
    assert denied.status_code==403
    response=client.post('/api/v1/auth/web/login',headers={'Origin':ORIGIN},json={'email':email,'password':PASSWORD})
    assert response.status_code==200
    assert 'refresh_token' not in response.json() and '_sid' not in response.json()
    refresh=client.cookies.get('refresh_token'); csrf=client.cookies.get('csrf_token')
    assert 'HttpOnly' in response.headers.get_list('set-cookie')[0]
    assert 'Secure' in response.headers.get_list('set-cookie')[0]
    assert 'Path=/' in response.headers.get_list('set-cookie')[1]
    assert client.post('/api/v1/auth/web/refresh',headers={'Origin':ORIGIN}).status_code==403
    renewed=client.post('/api/v1/auth/web/refresh',headers={'Origin':ORIGIN,'X-CSRF-Token':csrf})
    assert renewed.status_code==200,renewed.text
    assert client.post('/api/v1/auth/android/refresh',json={'refresh_token':client.cookies.get('refresh_token')}).status_code==401
    assert client.post('/api/v1/auth/logout',headers=headers(renewed.json())).status_code==204
    assert client.cookies.get('refresh_token') is None and client.cookies.get('csrf_token') is None


def test_org_isolation_and_live_roles(context):
    client,engine,_=context
    a,email=account(client); b,_=account(client)
    orga=sql(engine,"INSERT INTO organizaciones(nombre,tipo) VALUES('Simulado A','hogar')").lastrowid
    orgb=sql(engine,"INSERT INTO organizaciones(nombre,tipo) VALUES('Simulado B','institucion')").lastrowid
    for org,uid,role in [(orga,a['id'],'administrador'),(orgb,b['id'],'lector')]:
        sql(engine,'''INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
            SELECT :uid,:org,id FROM roles WHERE codigo=:role''',uid=uid,org=org,role=role)
    installation=sql(engine,"INSERT INTO instalaciones(organizacion_id,sector_id,nombre) VALUES(:org,1,'Sitio B')",org=orgb).lastrowid
    session=login(client,email)
    visible=client.get('/api/v1/organizaciones',headers=headers(session)).json()['datos']
    assert [row['id'] for row in visible]==[str(orga)]
    assert client.get(f'/api/v1/organizaciones/{orgb}/miembros',headers=headers(session)).status_code==404
    assert client.get(f'/api/v1/organizaciones/{orga}/instalaciones/{installation}',headers=headers(session)).status_code==404
    assert client.get(f'/api/v1/organizaciones/{orga}/miembros',headers=headers(session)).status_code==200
    sql(engine,"UPDATE membresias SET rol_id=(SELECT id FROM roles WHERE codigo='lector') WHERE usuario_id=:uid",uid=a['id'])
    assert client.get(f'/api/v1/organizaciones/{orga}/miembros',headers=headers(session)).status_code==403
    sql(engine,'UPDATE membresias SET activo=FALSE WHERE usuario_id=:uid',uid=a['id'])
    assert client.get('/api/v1/organizaciones',headers=headers(session)).json()['datos']==[]


def test_expired_wrong_audience_and_tampered_jwt(context):
    client,_,_=context
    _,email=account(client); session=login(client,email)
    claims=jwt.decode(session['access_token'],KEY,algorithms=['HS256'],audience='hidrico-clientes')
    for patch in [{'exp':1},{'aud':'ajeno'},{'iss':'ajeno'}]:
        altered=jwt.encode({**claims,**patch},KEY,algorithm='HS256')
        assert client.get('/api/v1/perfil',headers={'Authorization':'Bearer '+altered}).status_code==401
    assert client.get('/api/v1/perfil',headers={'Authorization':'Bearer '+session['access_token']+'x'}).status_code==401


def test_concurrent_refresh_commits_revocation(context):
    client,_,_=context
    _,email=account(client); session=login(client,email)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(lambda _:client.post('/api/v1/auth/android/refresh',json={'refresh_token':session['refresh_token']}),range(2)))
    assert sorted(r.status_code for r in responses)==[200,401],[(r.status_code,r.text) for r in responses]
    winner=next(r.json() for r in responses if r.status_code==200)
    assert client.get('/api/v1/perfil',headers=headers(winner)).status_code==401


def test_rate_limit_is_durable(context):
    client,_,config=context
    _,email=account(client)
    config.auth_attempts=2
    for _ in range(2):
        assert client.post('/api/v1/auth/android/login',json={'email':email,'password':'incorrecta'}).status_code==401
    response=client.post('/api/v1/auth/android/login',json={'email':email,'password':PASSWORD})
    assert response.status_code==429 and int(response.headers['Retry-After'])>0


@pytest.mark.parametrize('role', ['administrador','operador','analista','lector'])
def test_four_roles_and_org_disabled(context,role):
    client,engine,_=context
    user,email=account(client)
    org=sql(engine,"INSERT INTO organizaciones(nombre,tipo) VALUES('Rol simulado','hogar')").lastrowid
    sql(engine,'''INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
        SELECT :uid,:org,id FROM roles WHERE codigo=:role''',uid=user['id'],org=org,role=role)
    installation=sql(engine,"INSERT INTO instalaciones(organizacion_id,sector_id,nombre) VALUES(:org,1,'Prueba')",org=org).lastrowid
    session=login(client,email)
    endpoint=f'/api/v1/organizaciones/{org}/instalaciones/{installation}'
    assert client.get(endpoint,headers=headers(session)).status_code==200
    assert client.get(f'/api/v1/organizaciones/{org}/miembros',headers=headers(session)).status_code==(200 if role=='administrador' else 403)
    sql(engine,'UPDATE organizaciones SET activo=FALSE WHERE id=:org',org=org)
    assert client.get(endpoint,headers=headers(session)).status_code==404


def test_cursor_scope_and_expired_database_session(context):
    client,engine,_=context
    user,email=account(client)
    for _ in range(2):
        org=sql(engine,"INSERT INTO organizaciones(nombre,tipo) VALUES('Paginada','hogar')").lastrowid
        sql(engine,'INSERT INTO membresias(usuario_id,organizacion_id,rol_id) VALUES(:uid,:org,1)',uid=user['id'],org=org)
    session=login(client,email)
    first=client.get('/api/v1/organizaciones?limite=1',headers=headers(session)).json()
    cursor=first['siguiente_cursor']
    assert cursor
    second=client.get('/api/v1/organizaciones',params={'limite':1,'cursor':cursor},headers=headers(session)).json()
    assert second['datos'][0]['id']!=first['datos'][0]['id']
    assert client.get('/api/v1/organizaciones',params={'cursor':cursor+'x'},headers=headers(session)).status_code==422
    other,email2=account(client); session2=login(client,email2)
    assert client.get('/api/v1/organizaciones',params={'cursor':cursor},headers=headers(session2)).status_code==422
    sql(engine,'''UPDATE sesiones_usuario SET creada_en=UTC_TIMESTAMP(3)-INTERVAL 2 DAY,
        expira_en=UTC_TIMESTAMP(3)-INTERVAL 1 DAY WHERE usuario_id=:uid''',uid=user['id'])
    assert client.get('/api/v1/perfil',headers=headers(session)).status_code==401
