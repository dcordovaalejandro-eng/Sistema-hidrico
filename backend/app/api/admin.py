from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.auth import current_user, ip, service, sql_id
from app.api.auth_models import Id
from app.api.admin_models import (OrganizationInput, MemberPatch, InstallationInput, ReservoirInput,
                                  PointInput, SensorInput, SensorMonitoringInput, LinkInput, CalibrationInput, ConfigurationInput)
from app.core.errors import ErrorResponse
from app.repositories.auth import run
from app.services.admin import AdminService, public
from typing import Literal

router=APIRouter(prefix='/api/v1',tags=['administración'],
                 responses={n:{'model':ErrorResponse} for n in (400,401,403,404,409,422,429,503)})
ORG='/organizaciones/{organizacion_id}'
INS=ORG+'/instalaciones/{instalacion_id}'


def admin(request):
    return AdminService(service(request))


@router.get(INS+'/resumen')
def summary(organizacion_id:Id,instalacion_id:Id,request:Request,
            origen:Literal['real','simulado'],user=Depends(current_user)):
    svc=admin(request)
    with svc.scope(user,sql_id(organizacion_id),sql_id(instalacion_id)) as c:
        rows=run(c,'''SELECT s.id AS sensor_id,s.canal,s.tipo,p.nombre AS punto,
            d.uid,d.origen,d.estado,d.ultima_comunicacion,
            m.magnitud,m.valor,m.calidad,m.capturado_en,s.monitoreo_habilitado
            FROM sensores s JOIN dispositivos_iot d ON d.id=s.dispositivo_id
            JOIN puntos_medicion p ON p.id=s.punto_id
            LEFT JOIN mediciones m ON m.id=(
                SELECT m2.id FROM mediciones m2 JOIN mensajes_iot j ON j.id=m2.mensaje_id
                WHERE m2.sensor_id=s.id AND j.reloj_valido=TRUE AND j.origen=:origin
                AND m2.magnitud<>'contador_l' AND m2.capturado_en<=CURRENT_TIMESTAMP(3)
                ORDER BY m2.capturado_en DESC,m2.id DESC LIMIT 1)
            WHERE s.instalacion_id=:site AND s.activo=TRUE AND p.activo=TRUE
                AND d.origen=:origin AND d.estado<>'revocado'
            ORDER BY s.id LIMIT 101''',site=sql_id(instalacion_id),origin=origen).mappings().all()
        return {'datos':[public(r) for r in rows[:100]],'origen':origen,'hay_mas':len(rows)>100}


@router.get('/catalogos/sectores')
def sectors(request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    svc=admin(request); scope=f"sectores:{user['id']}"; last=svc._cursor(scope,encoded=cursor)
    with svc.auth.repository.transaction() as c:
        svc.auth._locked_user(c,user)
        rows=run(c,'SELECT id,codigo,nombre FROM sectores WHERE id>:last ORDER BY id LIMIT :lim',last=last,lim=limite+1).mappings().all()
    return {'datos':[public(r) for r in rows[:limite]],'siguiente_cursor':svc._cursor(scope,rows[limite-1]['id']) if len(rows)>limite else None}


@router.post('/organizaciones',status_code=201)
def create_org(body:OrganizationInput,request:Request,user=Depends(current_user)):
    return admin(request).create_org(user,body)


@router.patch(ORG+'/miembros/{usuario_id}')
def edit_member(organizacion_id:Id,usuario_id:Id,body:MemberPatch,request:Request,user=Depends(current_user)):
    return admin(request).edit_member(user,sql_id(organizacion_id),sql_id(usuario_id),body)


@router.get(ORG+'/instalaciones')
def installations(organizacion_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    return admin(request).list_resources(user,sql_id(organizacion_id),None,'instalaciones',limite,cursor)


@router.post(ORG+'/instalaciones',status_code=201)
def create_installation(organizacion_id:Id,body:InstallationInput,request:Request,user=Depends(current_user)):
    return admin(request).save(user,sql_id(organizacion_id),None,'instalaciones',body)


@router.patch(INS)
def edit_installation(organizacion_id:Id,instalacion_id:Id,body:InstallationInput,request:Request,user=Depends(current_user)):
    return admin(request).save(user,sql_id(organizacion_id),None,'instalaciones',body,sql_id(instalacion_id))


def add_resource_routes(kind,model):
    def listing(organizacion_id:Id,instalacion_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
        return admin(request).list_resources(user,sql_id(organizacion_id),sql_id(instalacion_id),kind,limite,cursor)
    def create(organizacion_id:Id,instalacion_id:Id,body:model,request:Request,user=Depends(current_user)):
        return admin(request).save(user,sql_id(organizacion_id),sql_id(instalacion_id),kind,body)
    def edit(organizacion_id:Id,instalacion_id:Id,recurso_id:Id,body:model,request:Request,user=Depends(current_user)):
        return admin(request).save(user,sql_id(organizacion_id),sql_id(instalacion_id),kind,body,sql_id(recurso_id))
    def deactivate(organizacion_id:Id,instalacion_id:Id,recurso_id:Id,request:Request,user=Depends(current_user)):
        admin(request).deactivate(user,sql_id(organizacion_id),sql_id(instalacion_id),kind,sql_id(recurso_id))
        return Response(status_code=204)
    router.add_api_route(INS+'/'+kind,listing,methods=['GET'],operation_id='listar_'+kind)
    router.add_api_route(INS+'/'+kind,create,methods=['POST'],status_code=201,operation_id='crear_'+kind)
    router.add_api_route(INS+'/'+kind+'/{recurso_id}',edit,methods=['PATCH'],operation_id='editar_'+kind)
    router.add_api_route(INS+'/'+kind+'/{recurso_id}',deactivate,methods=['DELETE'],status_code=204,operation_id='desactivar_'+kind)


for kind,model in [('reservorios',ReservoirInput),('puntos',PointInput),('sensores',SensorInput)]:
    add_resource_routes(kind,model)


@router.post(INS+'/vinculaciones',status_code=201,responses={200:{'description':'Vínculo existente del mismo usuario'}})
def link(organizacion_id:Id,instalacion_id:Id,body:LinkInput,request:Request,response:Response,user=Depends(current_user)):
    value,created=admin(request).link(user,sql_id(organizacion_id),sql_id(instalacion_id),body,ip(request))
    response.status_code=201 if created else 200
    return value


@router.patch(INS+'/sensores/{sensor_id}/monitoreo')
def sensor_monitoring(organizacion_id:Id,instalacion_id:Id,sensor_id:Id,body:SensorMonitoringInput,
                     request:Request,user=Depends(current_user)):
    return admin(request).set_sensor_monitoring(user,sql_id(organizacion_id),sql_id(instalacion_id),
                                                sql_id(sensor_id),body)


@router.get(INS+'/dispositivos')
def devices(organizacion_id:Id,instalacion_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    return admin(request).list_resources(user,sql_id(organizacion_id),sql_id(instalacion_id),'dispositivos',limite,cursor)


@router.delete(INS+'/dispositivos/{dispositivo_id}',status_code=204)
def revoke_device(organizacion_id:Id,instalacion_id:Id,dispositivo_id:Id,request:Request,user=Depends(current_user)):
    admin(request).deactivate(user,sql_id(organizacion_id),sql_id(instalacion_id),'dispositivos',sql_id(dispositivo_id))


@router.post(INS+'/sensores/{sensor_id}/calibraciones',status_code=201)
def calibrate(organizacion_id:Id,instalacion_id:Id,sensor_id:Id,body:CalibrationInput,request:Request,user=Depends(current_user)):
    return admin(request).calibration(user,sql_id(organizacion_id),sql_id(instalacion_id),sql_id(sensor_id),body)


@router.get(INS+'/sensores/{sensor_id}/calibraciones')
def calibrations(organizacion_id:Id,instalacion_id:Id,sensor_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    return admin(request).list_resources(user,sql_id(organizacion_id),sql_id(instalacion_id),'calibraciones',limite,cursor,sql_id(sensor_id))


@router.post(INS+'/configuraciones',status_code=201)
def configure(organizacion_id:Id,instalacion_id:Id,body:ConfigurationInput,request:Request,user=Depends(current_user)):
    return admin(request).configuration(user,sql_id(organizacion_id),sql_id(instalacion_id),body)


@router.get(INS+'/configuraciones')
def configurations(organizacion_id:Id,instalacion_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    return admin(request).list_resources(user,sql_id(organizacion_id),sql_id(instalacion_id),'configuraciones',limite,cursor)
