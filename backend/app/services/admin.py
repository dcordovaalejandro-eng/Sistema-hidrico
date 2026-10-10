import json
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal

from app.core.errors import ServiceError
from app.core.security import now_utc, token_hash
from app.repositories.auth import audit, one, run
from app.services.access import AccessService
from app.models.prototype import supports_channel

# Identificadores SQL exclusivamente internos. Ningún nombre de tabla llega del cliente.
RESOURCES={
    'reservorios':('reservorios',('id','instalacion_id','nombre','capacidad_l','altura_util_cm','geometria_json','activo')),
    'puntos':('puntos_medicion',('id','instalacion_id','reservorio_id','nombre','funcion','activo')),
    'sensores':('sensores',('id','instalacion_id','dispositivo_id','punto_id','canal','tipo','modelo','activo','monitoreo_habilitado')),
    'dispositivos':('dispositivos_iot',('id','instalacion_id','uid','firmware','origen','estado','ultima_comunicacion')),
    'instalaciones':('instalaciones',('id','organizacion_id','nombre','sector_id','zona_horaria','activo')),
    'calibraciones':('calibraciones_sensor',('id','sensor_id','version','vigente_desde','vigente_hasta','parametros_json')),
    'configuraciones':('configuraciones',('id','instalacion_id','version','vigente_desde','parametros_json')),
}


def public(row):
    result={}
    for k,v in row.items():
        if k.endswith('_json'):
            result[k[:-5]]=json.loads(v) if isinstance(v,str) else v
        elif k=='id' or k.endswith('_id'):
            result[k]=str(v) if v is not None else None
        elif isinstance(v,datetime):
            result[k]=v.isoformat(timespec='milliseconds')+'Z'
        elif isinstance(v,Decimal):
            result[k]=str(v)
        elif k=='activo':
            result[k]=bool(v)
        else:
            result[k]=v
    return result


class AdminService(AccessService):
    @contextmanager
    def scope(self,user,org,installation=None,write=False):
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c,user)
            if not one(c,'SELECT id FROM organizaciones WHERE id=:id AND activo=TRUE FOR UPDATE',id=org):
                raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Organización no disponible.')
            self.member(c,user,org,['administrador'] if write else None)
            if installation is not None:
                self.resource(c,'instalaciones',installation,org,'organizacion_id')
            yield c

    def resource(self,c,kind,rid,parent,parent_column='instalacion_id',active=True):
        table,columns=RESOURCES[kind]
        row=one(c,f"SELECT {','.join(columns)} FROM {table} WHERE id=:id AND {parent_column}=:parent FOR UPDATE",id=rid,parent=parent)
        if not row or (active and 'activo' in row and not row['activo']):
            raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Recurso no disponible.')
        return row

    def create_org(self,user,body):
        if not body.nombre.strip():
            raise ServiceError(422,'VALIDACION','Nombre requerido.')
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c,user)
            rid=one(c,'INSERT INTO organizaciones(nombre,tipo) VALUES(:name,:type) RETURNING id',name=body.nombre.strip(),type=body.tipo)['id']
            run(c,"INSERT INTO membresias(usuario_id,organizacion_id,rol_id) SELECT :uid,:org,id FROM roles WHERE codigo='administrador'",uid=user['id'],org=rid)
            audit(c,user['id'],'organizacion_creada','organizaciones',rid,rid)
            return {'id':str(rid),'nombre':body.nombre.strip(),'tipo':body.tipo,'activo':True,'mi_rol':'administrador'}

    def edit_member(self,user,org,target,body):
        with self.scope(user,org,write=True) as c:
            row=one(c,'''SELECT m.*,r.codigo FROM membresias m JOIN roles r ON r.id=m.rol_id
                WHERE m.organizacion_id=:org AND m.usuario_id=:target FOR UPDATE''',org=org,target=target)
            if not row:
                raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Miembro no disponible.')
            role=body.rol if body.rol is not None else row['codigo']
            active=body.activo if body.activo is not None else bool(row['activo'])
            if row['codigo']=='administrador' and row['activo'] and (role!='administrador' or not active):
                count=one(c,'''SELECT COUNT(*) AS n FROM membresias m JOIN roles r ON r.id=m.rol_id
                    JOIN usuarios u ON u.id=m.usuario_id WHERE m.organizacion_id=:org
                    AND m.activo=TRUE AND u.activo=TRUE AND r.codigo='administrador' ''',org=org)['n']
                if count<=1:
                    raise ServiceError(409,'ULTIMO_ADMINISTRADOR','Debe quedar un administrador activo.')
            run(c,'UPDATE membresias SET rol_id=(SELECT id FROM roles WHERE codigo=:role),activo=:active WHERE organizacion_id=:org AND usuario_id=:target',role=role,active=active,org=org,target=target)
            audit(c,user['id'],'membresia_actualizada','usuarios',target,org)
            name=one(c,'SELECT nombre FROM usuarios WHERE id=:id',id=target)['nombre']
            return {'usuario_id':str(target),'nombre':name,'rol':role,'activo':active}

    def set_sensor_monitoring(self,user,org,installation,sensor_id,body):
        with self.scope(user,org,installation,write=True) as c:
            sensor=self.resource(c,'sensores',sensor_id,installation)
            if not sensor['activo']:
                raise ServiceError(409,'SENSOR_RETIRADO','No se puede cambiar el monitoreo de un sensor retirado.')
            previous=bool(sensor['monitoreo_habilitado'])
            if previous==body.habilitado:
                return {'id':str(sensor_id),'monitoreo_habilitado':previous,'cambio':False}
            run(c,'UPDATE sensores SET monitoreo_habilitado=:enabled WHERE id=:id',
                enabled=body.habilitado,id=sensor_id)
            audit(c,user['id'],'sensor.monitoreo_actualizado','sensores',sensor_id,org,
                  {'schema_version':1,'motivo':body.motivo,'confirmado':body.confirmado,
                   'monitoreo_anterior':previous,'monitoreo_nuevo':body.habilitado})
            return {'id':str(sensor_id),'monitoreo_habilitado':body.habilitado,'cambio':True}

    def list_resources(self,user,org,installation,kind,limit,cursor,sensor=None):
        parent=org if kind=='instalaciones' else sensor if kind=='calibraciones' else installation
        parent_col='organizacion_id' if kind=='instalaciones' else 'sensor_id' if kind=='calibraciones' else 'instalacion_id'
        scope=f"{kind}:{user['id']}:{org}:{installation}:{sensor}"
        last=self._cursor(scope,encoded=cursor)
        table,columns=RESOURCES[kind]
        with self.scope(user,org,installation) as c:
            if sensor is not None:
                self.resource(c,'sensores',sensor,installation)
            if kind=='dispositivos':
                rows=run(c,'''SELECT d.id,d.instalacion_id,d.uid,d.firmware,d.origen,d.estado,d.ultima_comunicacion,
                    e.modelo_codigo,m.nombre AS modelo_nombre,m.revision_hardware,m.protocolo_version,
                    m.capacidades_json FROM dispositivos_iot d
                    JOIN equipos_provisionados e ON e.uid=d.uid
                    LEFT JOIN modelos_prototipo m ON m.codigo=e.modelo_codigo
                    WHERE d.instalacion_id=:parent AND d.id>:last ORDER BY d.id LIMIT :lim''',
                    parent=parent,last=last,lim=limit+1).mappings().all()
            else:
                rows=run(c,f"SELECT {','.join(columns)} FROM {table} WHERE {parent_col}=:parent AND id>:last ORDER BY id LIMIT :lim",parent=parent,last=last,lim=limit+1).mappings().all()
            return {'datos':[public(r) for r in rows[:limit]],'siguiente_cursor':self._cursor(scope,rows[limit-1]['id']) if len(rows)>limit else None}

    def save(self,user,org,installation,kind,body,rid=None):
        table,columns=RESOURCES[kind]
        parent_col='organizacion_id' if kind=='instalaciones' else 'instalacion_id'
        parent=org if kind=='instalaciones' else installation
        with self.scope(user,org,installation,write=True) as c:
            values=body.model_dump()
            if 'nombre' in values:
                values['nombre']=values['nombre'].strip()
                if not values['nombre']:
                    raise ServiceError(422,'VALIDACION','Nombre requerido.')
            if kind=='instalaciones' and not one(c,'SELECT id FROM sectores WHERE id=:id',id=values['sector_id']):
                raise ServiceError(422,'VALIDACION','Sector desconocido.')
            if kind=='reservorios':
                values['geometria_json']=json.dumps(values.pop('geometria'))
            if kind=='puntos' and values['reservorio_id']:
                self.resource(c,'reservorios',values['reservorio_id'],installation)
            if kind=='sensores':
                if rid is not None:
                    old_sensor=self.resource(c,'sensores',rid,installation)
                    if one(c,'SELECT id FROM mediciones WHERE sensor_id=:id LIMIT 1',id=rid) and any(
                        str(values[k])!=str(old_sensor[k]) for k in ('dispositivo_id','punto_id','canal','tipo')):
                        raise ServiceError(409,'HISTORICO_INMUTABLE','No reasignar sensores con histórico.')
                device=self.resource(c,'dispositivos',values['dispositivo_id'],installation)
                if device['estado']=='revocado':
                    raise ServiceError(409,'DISPOSITIVO_REVOCADO','Dispositivo revocado.')
                model=one(c,'''SELECT m.capacidades_json FROM equipos_provisionados e
                    JOIN modelos_prototipo m ON m.codigo=e.modelo_codigo
                    WHERE e.uid=:uid AND m.activo=TRUE''',uid=device['uid'])
                if not model:
                    raise ServiceError(409,'MODELO_NO_REGISTRADO','El dispositivo no tiene un modelo activo registrado.')
                capabilities=json.loads(model['capacidades_json']) if isinstance(model['capacidades_json'],str) else model['capacidades_json']
                if not supports_channel(capabilities,values['canal'],values['tipo']):
                    raise ServiceError(422,'CANAL_INCOMPATIBLE','Canal o tipo no declarado para este modelo físico.')
                point=self.resource(c,'puntos',values['punto_id'],installation)
                if (values['tipo']=='nivel') != (point['funcion']=='nivel'):
                    raise ServiceError(422,'VALIDACION','Sensor incompatible con función del punto.')
            if rid is not None:
                old=self.resource(c,kind,rid,parent,parent_col)
                if kind=='puntos' and (values['funcion']!=old['funcion'] or
                    (int(values['reservorio_id']) if values['reservorio_id'] is not None else None)!=old['reservorio_id']):
                    if one(c,'SELECT id FROM sensores WHERE punto_id=:id AND activo=TRUE LIMIT 1',id=rid):
                        raise ServiceError(409,'RECURSOS_ACTIVOS','Desactiva los sensores antes de cambiar la función o reservorio del punto.')
                if kind=='sensores':
                    history=one(c,'SELECT id FROM mediciones WHERE sensor_id=:id LIMIT 1',id=rid)
                elif kind=='puntos':
                    history=one(c,'''SELECT m.id FROM mediciones m JOIN sensores s ON s.id=m.sensor_id WHERE s.punto_id=:id LIMIT 1''',id=rid)
                elif kind=='reservorios':
                    history=one(c,'''SELECT m.id FROM mediciones m JOIN sensores s ON s.id=m.sensor_id JOIN puntos_medicion p ON p.id=s.punto_id WHERE p.reservorio_id=:id LIMIT 1''',id=rid)
                else:
                    history=False
                def same(k):
                    if k.endswith('_json'):
                        current = json.loads(old[k]) if isinstance(old[k], str) else old[k]
                        candidate = json.loads(values[k]) if isinstance(values[k], str) else values[k]
                        return candidate == current
                    if isinstance(old[k],Decimal):
                        return Decimal(str(values[k]))==old[k]
                    if k.endswith('_id'):
                        return (int(values[k]) if values[k] is not None else None)==old[k]
                    return values[k]==old[k]
                if history and any(not same(k) for k in values if k not in ('nombre','modelo')):
                    raise ServiceError(409,'HISTORICO_INMUTABLE','No reasignar ni recalibrar geometría con histórico.')
                assignments=','.join(
                    f'{key}=CAST(:{key} AS JSONB)' if key.endswith('_json') else f'{key}=:{key}'
                    for key in values)
                run(c,f'UPDATE {table} SET {assignments} WHERE id=:_id',**values,_id=rid)
            else:
                values[parent_col]=parent
                names=','.join(values)
                placeholders=','.join(f'CAST(:{key} AS JSONB)' if key.endswith('_json') else ':'+key
                                      for key in values)
                rid=one(c,f'INSERT INTO {table}({names}) VALUES({placeholders}) RETURNING id',**values)['id']
            audit(c,user['id'],'recurso_guardado',table,rid,org)
            return public(self.resource(c,kind,rid,parent,parent_col))

    def deactivate(self,user,org,installation,kind,rid):
        with self.scope(user,org,installation,write=True) as c:
            row=self.resource(c,kind,rid,installation,active=False)
            table,_=RESOURCES[kind]
            if kind=='reservorios' and one(c,'SELECT id FROM puntos_medicion WHERE reservorio_id=:id AND activo=TRUE LIMIT 1',id=rid):
                raise ServiceError(409,'RECURSOS_ACTIVOS','Desactiva primero los puntos del reservorio.')
            if kind=='puntos' and one(c,'SELECT id FROM sensores WHERE punto_id=:id AND activo=TRUE LIMIT 1',id=rid):
                raise ServiceError(409,'RECURSOS_ACTIVOS','Desactiva primero los sensores del punto.')
            if kind=='dispositivos':
                # Bloqueo de inventario serializa revocación y reclamación.
                one(c,'SELECT uid FROM equipos_provisionados WHERE uid=:uid FOR UPDATE',uid=row['uid'])
                run(c,"UPDATE dispositivos_iot SET estado='revocado' WHERE id=:id",id=rid)
                run(c,'UPDATE equipos_provisionados SET revocado_en=COALESCE(revocado_en,:now) WHERE uid=:uid',now=now_utc(),uid=row['uid'])
            else:
                run(c,f'UPDATE {table} SET activo=FALSE WHERE id=:id',id=rid)
            audit(c,user['id'],'recurso_desactivado',table,rid,org)

    def link(self,user,org,installation,body,ip):
        self.auth.throttle('vincular-ip',ip,50)
        self.auth.throttle('vincular-serial',body.uid)
        error=ServiceError(409,'VINCULACION_NO_DISPONIBLE','No se pudo vincular el dispositivo.')
        with self.scope(user,org,installation,write=True) as c:
            equipment=one(c,'SELECT * FROM equipos_provisionados WHERE uid=:uid FOR UPDATE',uid=body.uid)
            if not equipment or equipment['revocado_en']:
                raise error
            activation=one(c,'SELECT * FROM activaciones_equipo WHERE equipo_uid=:uid AND token_hash=:hash FOR UPDATE',uid=body.uid,hash=token_hash(body.codigo_activacion.get_secret_value()))
            if not activation or activation['revocada_en']:
                raise error
            model=one(c,'''SELECT codigo,nombre,revision_hardware,protocolo_version,capacidades_json,activo
                FROM modelos_prototipo WHERE codigo=:code''',code=equipment['modelo_codigo']) if equipment['modelo_codigo'] else None
            def linked(rid):
                data=public(self.resource(c,'dispositivos',rid,installation))
                data.update(modelo_codigo=equipment['modelo_codigo'],
                            modelo_nombre=model['nombre'] if model else None,
                            revision_hardware=model['revision_hardware'] if model else None,
                            protocolo_version=model['protocolo_version'] if model else None,
                            capacidades=json.loads(model['capacidades_json']) if model and isinstance(model['capacidades_json'],str) else model['capacidades_json'] if model else None)
                return data
            device=one(c,'SELECT id,instalacion_id,estado FROM dispositivos_iot WHERE uid=:uid FOR UPDATE',uid=body.uid)
            if activation['consumida_en']:
                if (activation['consumida_por']==user['id'] and device and device['instalacion_id']==installation and device['estado']!='revocado'):
                    return linked(device['id']),False
                raise error
            now=now_utc()
            if activation['expira_en']<=now or device or not model or not model['activo']:
                raise error
            rid=one(c,'''INSERT INTO dispositivos_iot(instalacion_id,uid,credencial_ref,firmware,origen)
                VALUES(:installation,:uid,:credential,:firmware,:origin) RETURNING id''',installation=installation,uid=body.uid,
                credential=equipment['credencial_ref'],firmware=equipment['firmware'],origin=equipment['origen'])['id']
            run(c,'UPDATE activaciones_equipo SET consumida_en=:now,consumida_por=:user WHERE id=:id',now=now,user=user['id'],id=activation['id'])
            audit(c,user['id'],'dispositivo_vinculado','dispositivos_iot',rid,org)
            return linked(rid),True

    def calibration(self,user,org,installation,sensor,body):
        with self.scope(user,org,installation,write=True) as c:
            row=self.resource(c,'sensores',sensor,installation)
            allowed={'caudal':['caudal_lmin','contador_l'],'nivel':['nivel_cm'],'presion':['presion_kpa'],'ph':['ph'],'turbidez':['turbidez_ntu']}
            if body.parametros.magnitud not in allowed[row['tipo']]:
                raise ServiceError(422,'VALIDACION','Magnitud incompatible.')
            if body.vigente_hasta is None:
                overlap=one(c,'''SELECT id FROM calibraciones_sensor WHERE sensor_id=:id
                    AND (vigente_hasta IS NULL OR vigente_hasta>:start) LIMIT 1''',
                    id=sensor,start=body.vigente_desde)
            else:
                overlap=one(c,'''SELECT id FROM calibraciones_sensor WHERE sensor_id=:id
                    AND (vigente_hasta IS NULL OR vigente_hasta>:start)
                    AND vigente_desde<:end LIMIT 1''',id=sensor,start=body.vigente_desde,
                    end=body.vigente_hasta)
            if overlap:
                raise ServiceError(409,'VIGENCIA_SOLAPADA','Ya existe calibración en ese periodo.')
            version=one(c,'SELECT COALESCE(MAX(version),0)+1 AS version FROM calibraciones_sensor WHERE sensor_id=:id',id=sensor)['version']
            parametros=body.parametros.model_dump(mode='json')
            parametros['trazabilidad'].update({'responsable_usuario_id':str(user['id']),
                'resultado':'registrada_no_verificada','registrada_en_utc':now_utc().isoformat(timespec='milliseconds')+'Z'})
            rid=one(c,'''INSERT INTO calibraciones_sensor(sensor_id,version,vigente_desde,vigente_hasta,parametros_json)
                VALUES(:sensor,:version,:start,:end,CAST(:params AS JSONB)) RETURNING id''',sensor=sensor,version=version,start=body.vigente_desde,
                end=body.vigente_hasta,params=json.dumps(parametros,ensure_ascii=False,allow_nan=False))['id']
            audit(c,user['id'],'calibracion_creada','calibraciones_sensor',rid,org,
                  {'schema_version':1,'version':version,'metodo':parametros['trazabilidad']['metodo'],
                   'patron_referencia':parametros['trazabilidad']['patron_referencia'],
                   'resultado':'registrada_no_verificada','proxima_calibracion':parametros['trazabilidad']['proxima_calibracion']})
            return public(self.resource(c,'calibraciones',rid,sensor,'sensor_id'))

    def configuration(self,user,org,installation,body):
        with self.scope(user,org,installation,write=True) as c:
            for rule in body.parametros.reglas:
                point=self.resource(c,'puntos',rule.punto_id,installation)
                if rule.tipo=='nivel_bajo' and (point['funcion']!='nivel' or not point['reservorio_id']):
                    raise ServiceError(422,'VALIDACION','Nivel bajo requiere punto de nivel con reservorio.')
            if one(c,'SELECT id FROM configuraciones WHERE instalacion_id=:id AND vigente_desde=:start',id=installation,start=body.vigente_desde):
                raise ServiceError(409,'VIGENCIA_DUPLICADA','Ya existe configuración en esa fecha.')
            version=one(c,'SELECT COALESCE(MAX(version),0)+1 AS version FROM configuraciones WHERE instalacion_id=:id',id=installation)['version']
            rid=one(c,'''INSERT INTO configuraciones(instalacion_id,version,vigente_desde,parametros_json,creado_por)
                VALUES(:installation,:version,:start,CAST(:params AS JSONB),:user) RETURNING id''',installation=installation,version=version,
                start=body.vigente_desde,params=body.parametros.model_dump_json(),user=user['id'])['id']
            audit(c,user['id'],'configuracion_creada','configuraciones',rid,org)
            return public(self.resource(c,'configuraciones',rid,installation))
