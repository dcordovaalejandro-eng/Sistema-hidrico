"""Ejecutar exclusivamente en la base aislada habilitada para pruebas admin."""
import os
from datetime import datetime, timedelta, timezone

import pytest

from test_admin_mysql import ctx, setup, equipment
from test_auth_mysql import account, login, headers, sql
from app.services.analytics.scheduled import run_once

pytestmark = [pytest.mark.integration, pytest.mark.skipif(
    os.environ.get('HIDRICO_TEST_ANALYTICS') != '1', reason='MySQL analytics aislado no habilitado')]


def test_scheduled_real_disconnection_and_dedup(ctx):
    client, engine, _ = ctx
    _, _, session, _, installation, base = setup(client)
    h = headers(session)
    serial, activation = equipment(engine, origin='real')
    linked = client.post(base+'/vinculaciones', headers=h,
                         json={'uid': serial, 'codigo_activacion': activation})
    assert linked.status_code == 201, linked.text
    device_id = linked.json()['id']
    config = client.post(base+'/configuraciones', headers=h, json={
        'vigente_desde': '2026-01-01T00:00:00.000Z',
        'parametros': {'schema_version': 1, 'cadencia_s': 60,
                       'desconexion_s': 180, 'reglas': []}})
    assert config.status_code == 201, config.text
    sql(engine, "UPDATE dispositivos_iot SET estado='activo', ultima_comunicacion=UTC_TIMESTAMP(3)-INTERVAL 10 MINUTE WHERE id=:id", id=device_id)
    first = run_once(engine)
    assert first['estado'] == 'completado', first
    assert first['procesadas'] >= 1
    second = run_once(engine)
    assert second['estado'] == 'completado', second
    count = sql(engine, '''SELECT COUNT(*) FROM alertas WHERE instalacion_id=:site
        AND tipo='comunicacion_perdida' AND origen='real' ''', site=installation).scalar_one()
    assert count == 1


def test_persistence_origin_scope_and_alert_lifecycle(ctx):
    client, engine, _ = ctx
    user, email, session, org, installation, base = setup(client)
    h = headers(session)
    response = client.post(base+'/puntos',headers=h,json={
        'nombre':'Consumo','reservorio_id':None,'funcion':'consumo_directo'})
    assert response.status_code == 201,response.text
    point = response.json()['id']
    end = datetime.now(timezone.utc).replace(minute=0,second=0,microsecond=0)
    start = end-timedelta(hours=150)
    for i in range(150):
        t = (start+timedelta(hours=i)).replace(tzinfo=None)
        sql(engine, '''INSERT INTO consumo_historico
            (punto_id,inicio_utc,fin_utc,granularidad,volumen_l,cobertura,calidad,metodo,version_calculo,origen)
            VALUES (:point,:start,:end,'hora',:value,1,'completo','totalizador','test-v1','real')''',
            point=point,start=t,end=t+timedelta(hours=1),value=400 if i>=147 else 100)
    q={'instalacion_id':installation,'desde':start.isoformat(),'hasta':end.isoformat(),'horizonte':24}
    response=client.get('/api/v1/analytics/patterns',headers=h,params=q)
    assert response.status_code==200,response.text
    assert response.json()['datos'][0]['consumo_esperado']==100
    response=client.get('/api/v1/analytics/predictions',headers=h,params=q)
    assert response.status_code==200,response.text
    assert response.json()['datos']
    response=client.get('/api/v1/analytics/predictions',headers=h,params=dict(q,origen='simulado'))
    assert response.json()['estado']=='historial insuficiente'
    run=client.post('/api/v1/analytics/runs',headers=h,params=q)
    assert run.status_code==200,run.text
    assert run.json()['alertas']
    repeated=client.post('/api/v1/analytics/runs',headers=h,params=q)
    assert run.json()['ejecucion_id']==repeated.json()['ejecucion_id']
    alerts=client.get('/api/v1/analytics/alerts',headers=h,params=q)
    assert alerts.status_code==200,alerts.text
    alert=alerts.json()['datos'][0]
    url='/api/v1/analytics/alerts/'+alert['id']
    assert client.get(url,headers=h,params=q).json()['estado']=='activa'
    assert client.patch(url,headers=h,params=q,json={'estado':'resuelta'}).status_code==200
    client.post('/api/v1/analytics/runs',headers=h,params=q)
    assert client.get(url,headers=h,params=q).json()['estado']=='resuelta'
    assert client.patch(url,headers=h,params=q,json={'estado':'ignorada'}).status_code==200
    assert client.patch(url,headers=h,params=q,json={'estado':'activa'}).status_code==200
    assert client.patch(url,headers=h,params=q,json={'estado':'invalido'}).status_code==422
    # Usuario ajeno: no puede leer ni modificar la instalación ni sus alertas.
    _,other_email=account(client)
    other=headers(login(client,other_email))
    for endpoint in ['/patterns','/predictions','/alerts','/alerts/'+alert['id']]:
        assert client.get('/api/v1/analytics'+endpoint,headers=other,params=q).status_code==404
    assert client.patch(url,headers=other,params=q,json={'estado':'ignorada'}).status_code==404
    assert client.post('/api/v1/analytics/runs',headers=other,params=q).status_code==404
    # Lector miembro: puede consultar pero no publicar resultados ni cambiar estados.
    sql(engine,"""INSERT INTO membresias(organizacion_id,usuario_id,rol_id,activo)
        SELECT :org,:uid,id,TRUE FROM roles WHERE codigo='lector'""",org=org,uid=login(client,other_email)['usuario']['id'])
    assert client.get('/api/v1/analytics/patterns',headers=other,params=q).status_code==200
    assert client.patch(url,headers=other,params=q,json={'estado':'ignorada'}).status_code==403
    assert client.post('/api/v1/analytics/runs',headers=other,params=q).status_code==403


def test_no_history_and_operational_threshold_configuration(ctx):
    client,engine,_=ctx
    _,_,session,_,installation,base=setup(client)
    h=headers(session)
    q={'instalacion_id':installation}
    response=client.get('/api/v1/analytics/predictions',headers=h,params=q)
    assert response.status_code==200,response.text
    assert response.json()['estado']=='historial insuficiente'
    response=client.post(base+'/configuraciones',headers=h,json={
        'vigente_desde':datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z'),
        'parametros':{'schema_version':1,'cadencia_s':60,'desconexion_s':180,'reglas':[],
                      'analytics':{'nivel_min_cm':20,'presion_min_kpa':50}}})
    assert response.status_code==201,response.text
