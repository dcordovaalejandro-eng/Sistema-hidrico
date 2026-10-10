import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from app.core.config import Settings
from app.core.errors import ServiceError
from app.main import create_app
from app.provision import provision, register_model
from app.models.prototype import PrototypeModel
from app.repositories.auth import AuthRepository
from app.repositories.database import create_database_engine
from test_auth_mysql import account,login,headers,sql,KEY,ORIGIN,PASSWORD

pytestmark=[pytest.mark.integration,pytest.mark.skipif(os.environ.get('HIDRICO_TEST_ADMIN')!='1',reason='MySQL admin aislado no habilitado')]


class Mailbox:
    def __init__(self): self.messages=[]; self.fail=False
    def ensure(self): pass
    def send(self,email,purpose,token):
        if self.fail: raise ServiceError(503,'CORREO_NO_DISPONIBLE','Correo no disponible.')
        self.messages.append((email,purpose,token))
    def token(self,email,purpose): return next(t for e,p,t in reversed(self.messages) if e==email and p==purpose)


@pytest.fixture
def ctx():
    database=os.environ['HIDRICO_TEST_ADMIN_DATABASE']; port=int(os.environ['HIDRICO_TEST_PORT'])
    assert database.startswith('hidrico_h9_') and port!=3306
    config=Settings(_env_file=None,app_env='test',db_port=port,db_name=database,db_user='root',
                    db_password='',jwt_secret=KEY,cors_origins=[ORIGIN],auth_attempts=100)
    engine=create_database_engine(config); app=create_app(config); box=Mailbox(); app.state.mailer=box
    with TestClient(app,base_url='https://api.test',client=(uuid4().hex,50000)) as client:
        yield client,engine,box
    engine.dispose()


def setup(client):
    user,email=account(client); session=login(client,email); h=headers(session)
    response=client.post('/api/v1/organizaciones',headers=h,json={'nombre':'Organización de prueba','tipo':'hogar'})
    assert response.status_code==201,response.text
    org=response.json()['id']
    response=client.post(f'/api/v1/organizaciones/{org}/instalaciones',headers=h,json={'nombre':'Casa de prueba','sector_id':'1','zona_horaria':'America/Lima'})
    assert response.status_code==201,response.text
    inst=response.json()['id']
    return user,email,session,org,inst,f'/api/v1/organizaciones/{org}/instalaciones/{inst}'


def verify(client,box,email):
    assert client.post('/api/v1/auth/solicitar-verificacion',json={'email':email}).status_code==202
    token=box.token(email,'verificar_email')
    assert client.post('/api/v1/auth/verificar-email',json={'token':token}).status_code==204
    return token


def equipment(engine,origin='simulado'):
    serial='SIM-'+uuid4().hex.upper()
    model_code='SIM-MODEL-'+uuid4().hex.upper()
    register_model(AuthRepository(engine),PrototypeModel(
        codigo=model_code,nombre='Prototipo de prueba',revision_hardware='r1',protocolo_version='1',
        cadencia_s=60,canales=[{'canal':'flujo','magnitud':'caudal_lmin','unidad':'L/min'}]))
    return serial,provision(AuthRepository(engine),serial,origin,'test:no-secret','test-v1',model_code)


def test_full_setup_and_link(ctx):
    client,engine,_=ctx
    user,email,session,org,inst,base=setup(client); h=headers(session)
    serial,code=equipment(engine)
    result=client.post(base+'/vinculaciones',headers=h,json={'uid':serial,'codigo_activacion':code})
    assert result.status_code==201,result.text
    device=result.json()
    assert 'credencial_ref' not in device and code not in result.text
    assert device['modelo_codigo'].startswith('SIM-MODEL-')
    assert device['modelo_nombre']=='Prototipo de prueba'
    assert client.post(base+'/vinculaciones',headers=h,json={'uid':serial,'codigo_activacion':code}).status_code==200
    point=client.post(base+'/puntos',headers=h,json={'nombre':'Suministro','reservorio_id':None,'funcion':'suministro'})
    assert point.status_code==201,point.text
    body={'dispositivo_id':device['id'],'punto_id':point.json()['id'],'canal':'flujo','tipo':'caudal','modelo':None}
    sensor=client.post(base+'/sensores',headers=h,json=body)
    assert sensor.status_code==201,sensor.text
    assert client.post(base+'/sensores',headers=h,json=body).status_code==409
    reservoir=client.post(base+'/reservorios',headers=h,json={'nombre':'Tanque','capacidad_l':'1000','altura_util_cm':'100','geometria':{'schema_version':1,'tipo':'seccion_constante'}})
    assert reservoir.status_code==201
    assert client.patch(base+'/puntos/'+point.json()['id'],headers=h,json={'nombre':'Nivel','reservorio_id':reservoir.json()['id'],'funcion':'nivel'}).status_code==409
    assert client.delete(base+'/puntos/'+point.json()['id'],headers=h).status_code==409
    assert client.delete(base+'/sensores/'+sensor.json()['id'],headers=h).status_code==204
    assert client.delete(base+'/puntos/'+point.json()['id'],headers=h).status_code==204
    assert sql(engine,'SELECT COUNT(*) FROM sensores WHERE id=:id',id=sensor.json()['id']).scalar_one()==1
    assert client.delete(base+'/dispositivos/'+device['id'],headers=h).status_code==204
    assert client.post(base+'/vinculaciones',headers=h,json={'uid':serial,'codigo_activacion':code}).status_code==409


def test_cross_org_references_and_readonly_member(ctx):
    client,engine,_=ctx
    _,_,a,orga,insta,basea=setup(client)
    b,_,sb,orgb,instb,baseb=setup(client)
    ra=client.post(basea+'/reservorios',headers=headers(a),json={'nombre':'Tanque','capacidad_l':'1000','altura_util_cm':'100','geometria':{'schema_version':1,'tipo':'seccion_constante'}})
    assert ra.status_code==201,ra.text
    assert client.post(baseb+'/puntos',headers=headers(sb),json={'nombre':'Ajeno','reservorio_id':ra.json()['id'],'funcion':'nivel'}).status_code==404
    assert client.get(basea+'/sensores',headers=headers(sb)).status_code==404
    sql(engine,"INSERT INTO membresias(usuario_id,organizacion_id,rol_id) SELECT :uid,:org,id FROM roles WHERE codigo='lector'",uid=b['id'],org=orga)
    assert client.get(basea+'/reservorios',headers=headers(sb)).status_code==200
    assert client.post(basea+'/puntos',headers=headers(sb),json={'nombre':'No permitido','reservorio_id':None,'funcion':'suministro'}).status_code==403
    assert client.post(basea+'/reservorios',headers=headers(a),json={'nombre':'Malo','capacidad_l':'-1','altura_util_cm':'100','geometria':{'schema_version':1,'tipo':'seccion_constante'}}).status_code==422


def test_calibrations_configuration_and_history(ctx):
    client,engine,_=ctx
    _,_,session,org,inst,base=setup(client); h=headers(session); serial,code=equipment(engine)
    device=client.post(base+'/vinculaciones',headers=h,json={'uid':serial,'codigo_activacion':code}).json()
    point=client.post(base+'/puntos',headers=h,json={'nombre':'Caudal','reservorio_id':None,'funcion':'suministro'}).json()
    body={'dispositivo_id':device['id'],'punto_id':point['id'],'canal':'flujo','tipo':'caudal','modelo':None}
    sensor=client.post(base+'/sensores',headers=h,json=body).json()
    cal={'vigente_desde':'2026-01-01T00:00:00.000Z','vigente_hasta':None,
         'parametros':{'schema_version':1,'magnitud':'caudal_lmin','factor':1,'offset':0,'minimo':0,'maximo':100,'incertidumbre':1,
                       'trazabilidad':{'metodo':'Comparacion con patron','patron_referencia':'FLW-STD-2026-001','proxima_calibracion':'2027-01-01'}}}
    endpoint=base+'/sensores/'+sensor['id']+'/calibraciones'
    r=client.post(endpoint,headers=h,json=cal); assert r.status_code==201,r.text
    assert r.json()['version']==1
    assert client.post(endpoint,headers=h,json=cal).status_code==409
    mid=sql(engine,'''INSERT INTO mensajes_iot(dispositivo_id,boot_id,secuencia,capturado_en,schema_version,tipo,reloj_valido,origen,cuerpo_json)
        VALUES(:device,:boot,1,'2026-01-01',1,'telemetria',TRUE,'simulado',JSON_OBJECT('test',true))''',device=device['id'],boot=str(uuid4())).lastrowid
    sql(engine,'''INSERT INTO mediciones(mensaje_id,dispositivo_id,sensor_id,capturado_en,magnitud,valor,calidad)
        VALUES(:m,:d,:s,'2026-01-01','caudal_lmin',2,'valida')''',m=mid,d=device['id'],s=sensor['id'])
    assert client.patch(base+'/sensores/'+sensor['id'],headers=h,json={**body,'canal':'otro'}).status_code==409
    renamed=client.patch(base+'/sensores/'+sensor['id'],headers=h,json={**body,'modelo':'Nuevo nombre'})
    assert renamed.status_code==200,renamed.text
    config={'vigente_desde':'2026-01-01T00:00:00.000Z','parametros':{'schema_version':1,'cadencia_s':10,'desconexion_s':60,'reglas':[
        {'tipo':'flujo_continuo','punto_id':point['id'],'habilitada':True,'umbral':2,'unidad':'litros_minuto','duracion_s':120,'min_observaciones':12}]}}
    r=client.post(base+'/configuraciones',headers=h,json=config); assert r.status_code==201,r.text
    assert client.post(base+'/configuraciones',headers=h,json=config).status_code==409
    config['parametros']['desconexion_s']=10
    assert client.post(base+'/configuraciones',headers=h,json=config).status_code==422


def test_concurrent_claim_one_owner(ctx):
    client,engine,_=ctx
    _,_,a,_,_,basea=setup(client); _,_,b,_,_,baseb=setup(client)
    serial,code=equipment(engine)
    def claim(pair):
        base,session=pair
        return client.post(base+'/vinculaciones',headers=headers(session),json={'uid':serial,'codigo_activacion':code})
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(claim,[(basea,a),(baseb,b)]))
    assert sorted(r.status_code for r in responses)==[201,409],[(r.status_code,r.text) for r in responses]
    assert sql(engine,'SELECT COUNT(*) FROM dispositivos_iot WHERE uid=:uid',uid=serial).scalar_one()==1
    assert sql(engine,'SELECT COUNT(*) FROM activaciones_equipo WHERE equipo_uid=:uid AND consumida_en IS NOT NULL',uid=serial).scalar_one()==1


def test_last_admin_and_live_member_changes(ctx):
    client,engine,_=ctx
    a,_,sa,org,_,_=setup(client)
    b,eb=account(client); sb=login(client,eb)
    endpoint=f'/api/v1/organizaciones/{org}/miembros/'
    assert client.patch(endpoint+a['id'],headers=headers(sa),json={'activo':False}).status_code==409
    sql(engine,"INSERT INTO membresias(usuario_id,organizacion_id,rol_id) SELECT :uid,:org,id FROM roles WHERE codigo='administrador'",uid=b['id'],org=org)
    def demote(pair):
        user,s=pair
        return client.patch(endpoint+user['id'],headers=headers(s),json={'rol':'lector'})
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(demote,[(a,sa),(b,sb)]))
    assert sorted(r.status_code for r in responses)==[200,409],[(r.status_code,r.text) for r in responses]
    assert sql(engine,"SELECT COUNT(*) FROM membresias m JOIN roles r ON r.id=m.rol_id WHERE organizacion_id=:org AND m.activo=TRUE AND r.codigo='administrador'",org=org).scalar_one()==1


def test_verification_invitation_and_recovery(ctx):
    client,engine,box=ctx
    a,email,sa,org,_,_=setup(client); h=headers(sa)
    b,eb=account(client); sb=login(client,eb)
    verify(client,box,email); verify(client,box,eb)
    endpoint=f'/api/v1/organizaciones/{org}/invitaciones'
    response=client.post(endpoint,headers=h,json={'email_destino':eb,'rol':'operador'})
    assert response.status_code==201,response.text
    token=box.token(eb,'invitacion')
    assert token not in response.text
    assert client.post('/api/v1/invitaciones/aceptar',headers=h,json={'token':token}).status_code==409
    accepted=client.post('/api/v1/invitaciones/aceptar',headers=headers(sb),json={'token':token})
    assert accepted.status_code==200,accepted.text
    assert accepted.json()['mi_rol']=='operador'
    assert client.post('/api/v1/invitaciones/aceptar',headers=headers(sb),json={'token':token}).status_code==409
    assert client.post('/api/v1/auth/solicitar-recuperacion',json={'email':eb}).status_code==202
    recovery=box.token(eb,'recuperar_password')
    assert client.post('/api/v1/auth/verificar-email',json={'token':recovery}).status_code==409
    assert client.post('/api/v1/auth/recuperar',json={'token':recovery,'password_nueva':'Nueva-recuperada-12345'}).status_code==204
    assert client.get('/api/v1/perfil',headers=headers(sb)).status_code==401
    login(client,eb,'Nueva-recuperada-12345')


def test_invitation_revoked_expired_and_mail_failure(ctx):
    client,engine,box=ctx
    a,email,sa,org,_,_=setup(client); b,eb=account(client); sb=login(client,eb)
    verify(client,box,email); verify(client,box,eb)
    endpoint=f'/api/v1/organizaciones/{org}/invitaciones'
    r=client.post(endpoint,headers=headers(sa),json={'email_destino':eb,'rol':'lector'})
    assert r.status_code==201,r.text
    token=box.token(eb,'invitacion')
    assert client.delete(endpoint+'/'+r.json()['id'],headers=headers(sa)).status_code==204
    assert client.post('/api/v1/invitaciones/aceptar',headers=headers(sb),json={'token':token}).status_code==409
    r=client.post(endpoint,headers=headers(sa),json={'email_destino':eb,'rol':'lector'})
    token=box.token(eb,'invitacion')
    sql(engine,'UPDATE invitaciones_organizacion SET creada_en=UTC_TIMESTAMP(3)-INTERVAL 2 DAY,expira_en=UTC_TIMESTAMP(3)-INTERVAL 1 DAY WHERE id=:id',id=r.json()['id'])
    assert client.post('/api/v1/invitaciones/aceptar',headers=headers(sb),json={'token':token}).status_code==409
    box.fail=True
    assert client.post(endpoint,headers=headers(sa),json={'email_destino':eb,'rol':'lector'}).status_code==503
    assert sql(engine,'SELECT COUNT(*) FROM invitaciones_organizacion WHERE organizacion_id=:org AND aceptada_en IS NULL AND revocada_en IS NULL AND expira_en>UTC_TIMESTAMP(3)',org=org).scalar_one()==0


def test_runtime_openapi_and_default_mail_disabled(ctx):
    client,_,_=ctx
    validate(client.get('/openapi.json').json())
    from app.services.mail import SmtpMailer
    client.app.state.mailer=SmtpMailer(client.app.state.settings)
    assert client.post('/api/v1/auth/solicitar-verificacion',json={'email':'nobody@example.com'}).status_code==503
