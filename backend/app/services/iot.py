import json
import hmac
from datetime import timezone

from app.core.errors import ServiceError
from app.core.security import now_utc
from app.repositories.auth import one, run


ALLOWED = {
    'caudal': {'caudal_lmin', 'contador_l'},
    'nivel': {'nivel_cm'},
    'presion': {'presion_kpa'},
    'ph': {'ph'},
    'turbidez': {'turbidez_ntu'},
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


class IoTService:
    def __init__(self, auth):
        self.auth = auth

    def receive(self, message, credential):
        # credencial_ref apunta al secreto administrado por el despliegue. Mientras
        # no exista un vault integrado, el entorno de desarrollo guarda el valor
        # de prueba allí; nunca se devuelve ni se registra.
        with self.auth.repository.transaction() as c:
            device = one(c, '''SELECT id,uid,instalacion_id,origen,estado,credencial_ref
                FROM dispositivos_iot WHERE uid=:uid FOR UPDATE''', uid=message.uid)
            if not device or device['estado'] == 'revocado' or not hmac.compare_digest(
                    str(device['credencial_ref']), credential):
                raise ServiceError(401, 'DISPOSITIVO_NO_AUTORIZADO', 'Credencial de dispositivo inválida.')
            if device['origen'] != message.origen:
                raise ServiceError(409, 'ORIGEN_INCONSISTENTE', 'El origen no coincide con el dispositivo.')

            sequence = int(message.secuencia)
            existing = one(c, '''SELECT id,cuerpo_json,recibido_en FROM mensajes_iot
                WHERE dispositivo_id=:device AND boot_id=:boot AND secuencia=:seq FOR UPDATE''',
                device=device['id'], boot=message.boot_id, seq=sequence)
            body = message.model_dump(mode='json')
            body_json = canonical(body)
            if existing:
                saved = existing['cuerpo_json']
                saved_json = canonical(json.loads(saved) if isinstance(saved, str) else saved)
                if saved_json != body_json:
                    raise ServiceError(409, 'CLAVE_IOT_CONFLICTIVA', 'La clave de mensaje ya existe con otro contenido.')
                return self._result(message, existing['id'], existing['recibido_en'], 'duplicado'), 200

            captured = None
            if message.capturado_en is not None:
                captured = message.capturado_en.astimezone(timezone.utc).replace(tzinfo=None)
            received = now_utc()
            message_id = one(c, '''INSERT INTO mensajes_iot
                (dispositivo_id,boot_id,secuencia,capturado_en,recibido_en,schema_version,tipo,reloj_valido,origen,cuerpo_json)
                VALUES(:device,:boot,:seq,:captured,:received,:version,:type,:clock,:origin,CAST(:body AS JSONB))
                RETURNING id''',
                device=device['id'], boot=message.boot_id, seq=sequence, captured=captured,
                received=received, version=message.schema_version, type=message.tipo,
                clock=message.reloj_valido, origin=message.origen, body=body_json)['id']

            for reading in message.lecturas:
                sensor = one(c, '''SELECT id,tipo,activo,monitoreo_habilitado FROM sensores
                    WHERE dispositivo_id=:device AND canal=:channel FOR UPDATE''',
                    device=device['id'], channel=reading.canal)
                if not sensor or not sensor['activo']:
                    raise ServiceError(422, 'SENSOR_NO_DISPONIBLE', 'Sensor no disponible para el dispositivo.')
                if reading.magnitud not in ALLOWED[sensor['tipo']]:
                    raise ServiceError(422, 'MAGNITUD_INCOMPATIBLE', 'Magnitud incompatible con el sensor.')
                calibration_id = None
                when = captured or received
                calibration = one(c, '''SELECT id,parametros_json FROM calibraciones_sensor
                    WHERE sensor_id=:sensor AND vigente_desde<=:when
                      AND (vigente_hasta IS NULL OR vigente_hasta>:when)
                    ORDER BY version DESC LIMIT 1''', sensor=sensor['id'], when=when)
                if calibration:
                    calibration_id = calibration['id']
                    params = calibration['parametros_json']
                    if isinstance(params, str):
                        params = json.loads(params)
                    if params.get('magnitud') != reading.magnitud:
                        raise ServiceError(422, 'CALIBRACION_INCOMPATIBLE', 'Calibración incompatible con la magnitud.')
                    if reading.calidad in ('valida', 'sospechosa') and not (
                            params.get('minimo', 0) <= reading.valor <= params.get('maximo', reading.valor)):
                        raise ServiceError(422, 'VALOR_FUERA_DE_RANGO', 'El valor excede el rango calibrado.')
                elif reading.calidad in ('valida', 'sospechosa'):
                    raise ServiceError(422, 'CALIBRACION_AUSENTE', 'No existe calibración vigente para la lectura.')
                run(c, '''INSERT INTO mediciones
                    (mensaje_id,dispositivo_id,sensor_id,calibracion_id,capturado_en,magnitud,valor,calidad,error_codigo,contador_epoch,monitoreo_habilitado_en_captura)
                    VALUES(:message,:device,:sensor,:calibration,:captured,:magnitude,:value,:quality,:error,:epoch,:monitoring)''',
                    message=message_id, device=device['id'], sensor=sensor['id'], calibration=calibration_id,
                    captured=captured, magnitude=reading.magnitud, value=reading.valor, quality=reading.calidad,
                    error=reading.error_codigo, epoch=reading.contador_epoch,
                    monitoring=sensor['monitoreo_habilitado'])
            run(c, "UPDATE dispositivos_iot SET ultima_comunicacion=:received, estado='activo' WHERE id=:id",
                received=received, id=device['id'])
            return self._result(message, message_id, received, 'persistido'), 201

    @staticmethod
    def _result(message, message_id, received, state):
        return {'schema_version': 1, 'uid': message.uid, 'boot_id': message.boot_id,
                'secuencia': message.secuencia, 'estado': state, 'mensaje_id': str(message_id),
                'recibido_en': received.isoformat(timespec='milliseconds') + 'Z'}
