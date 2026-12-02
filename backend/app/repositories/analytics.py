"""SQL parametrizado; el servicio mantiene la autorización en la misma transacción."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

from app.core.errors import ServiceError
from app.models.analytics import Thresholds
from app.repositories.auth import one, run
from app.services.analytics.incidents import incident_specs


class AnalyticsRepository:
    def __init__(self, connection):
        self.c = connection

    def dataset(self, q):
        params = dict(id=q.instalacion_id, start=q.desde.replace(tzinfo=None),
                      end=q.hasta.replace(tzinfo=None), origin=q.origen)
        # Limite explícito: jamás calcular silenciosamente sobre historia truncada.
        rows = [dict(r) for r in run(self.c, '''SELECT m.capturado_en AS timestamp,
            s.punto_id, m.sensor_id, m.magnitud AS variable, m.valor, m.calidad,
            msg.origen, s.instalacion_id, m.id AS medicion_id, m.calibracion_id, m.contador_epoch,
            msg.recibido_en AS available_at
            FROM mediciones m JOIN sensores s ON s.id=m.sensor_id
            JOIN mensajes_iot msg ON msg.id=m.mensaje_id
            WHERE s.instalacion_id=:id AND s.activo=TRUE AND s.monitoreo_habilitado=TRUE
            AND m.monitoreo_habilitado_en_captura=TRUE AND msg.origen=:origin
            AND msg.reloj_valido=TRUE AND m.capturado_en>=:start AND m.capturado_en<:end
            AND msg.recibido_en<=:end
            ORDER BY m.capturado_en,m.id LIMIT 100001''', **params).mappings()]
        consumption = [dict(r) for r in run(self.c, '''SELECT h.inicio_utc AS timestamp,
            h.punto_id, NULL AS sensor_id, 'consumo_l' AS variable, h.volumen_l AS valor,
            'valida' AS calidad, h.origen, p.instalacion_id, h.id AS agregado_id,
            h.metodo, h.version_calculo, h.cobertura, h.actualizado_en AS available_at
            FROM consumo_historico h JOIN puntos_medicion p ON p.id=h.punto_id
            WHERE p.instalacion_id=:id AND p.activo=TRUE AND h.origen=:origin
            AND h.granularidad='hora' AND h.calidad='completo' AND h.cobertura=1
            AND h.inicio_utc>=:start AND h.fin_utc<=:end
            AND h.actualizado_en<=:end
            AND EXTRACT(EPOCH FROM (h.fin_utc-h.inicio_utc))=3600
            ORDER BY h.inicio_utc,h.id LIMIT 100001''', **params).mappings()]
        if len(rows) > 100000 or len(consumption) > 100000:
            raise ServiceError(422, 'RANGO_EXCESIVO', 'Reduzca el rango temporal: supera 100000 observaciones.')
        from app.services.analytics.features import consumption_from_counters
        derived = consumption_from_counters(rows, q.hasta)
        existing = {(str(r['punto_id']), r['timestamp']) for r in consumption}
        return [r for r in rows if r['variable'] != 'contador_l'] + consumption + [
            r for r in derived if (str(r['punto_id']), r['timestamp']) not in existing]

    def thresholds(self, q):
        row = one(self.c, '''SELECT parametros_json FROM configuraciones
            WHERE instalacion_id=:id AND vigente_desde<=:end ORDER BY version DESC LIMIT 1''',
                  id=q.instalacion_id, end=q.hasta.replace(tzinfo=None))
        data = row['parametros_json'] if row else {}
        if isinstance(data, str):
            data = json.loads(data)
        return Thresholds.model_validate(data.get('analytics', {}))

    def save(self, q, result, rows):
        # Identidad por datos + parámetros: repetir un cálculo no reactiva alertas resueltas.
        source_hash = hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()
        fingerprint = hashlib.sha256(json.dumps(
            [q.instalacion_id, q.origen, q.horizonte, source_hash, result],
            sort_keys=True, default=str).encode()).hexdigest()
        run(self.c, '''INSERT INTO analytics_ejecuciones
            (id,instalacion_id,origen,desde,hasta,modelo,dataset_hash,resultado_json)
            VALUES (:key,:id,:origin,:start,:end,:model,:hash,CAST(:result AS JSONB))
            ON CONFLICT (id) DO NOTHING''', key=fingerprint, id=q.instalacion_id,
            origin=q.origen, start=q.desde.replace(tzinfo=None), end=q.hasta.replace(tzinfo=None),
            model=result['modelo'], hash=source_hash, result=json.dumps(result, ensure_ascii=False))
        for alert in result['alertas']:
            key = hashlib.sha256(json.dumps([q.instalacion_id, q.origen, alert], sort_keys=True).encode()).hexdigest()
            run(self.c, '''INSERT INTO alertas_predictivas
                (id,ejecucion_id,instalacion_id,origen,tipo_alerta,severidad,probabilidad,
                 fecha_estimada,estado,detalle_json)
                VALUES (:key,:execution,:id,:origin,:kind,:severity,:probability,:date,'activa',CAST(:detail AS JSONB))
                ON CONFLICT (id) DO NOTHING''', key=key, execution=fingerprint,
                id=q.instalacion_id, origin=q.origen, kind=alert['tipo_alerta'],
                severity=alert['severidad'], probability=alert['probabilidad'],
                date=alert['fecha_estimada'].replace('Z', '+00:00')[:19].replace('T', ' '),
                detail=json.dumps(alert, ensure_ascii=False))
        return fingerprint

    def alerts(self, q, alert_id=None):
        rows = run(self.c, '''SELECT id,estado,detalle_json FROM alertas_predictivas
            WHERE instalacion_id=:installation AND origen=:origin
            AND (CAST(:key AS TEXT) IS NULL OR id=CAST(:key AS TEXT))
            AND (CAST(:key AS TEXT) IS NOT NULL OR (fecha_estimada>=:start AND fecha_estimada<:end))
            AND (CAST(:severity AS TEXT) IS NULL OR severidad=CAST(:severity AS TEXT))
            AND (CAST(:kind AS TEXT) IS NULL OR tipo_alerta=CAST(:kind AS TEXT))
            AND (CAST(:state AS TEXT) IS NULL OR estado=CAST(:state AS TEXT))
            ORDER BY fecha_estimada DESC,id LIMIT :lim OFFSET :offset''',
            installation=q.instalacion_id, origin=q.origen, key=alert_id,
            start=q.desde.replace(tzinfo=None), end=(q.hasta.replace(tzinfo=None) + timedelta(hours=q.horizonte)),
            severity=q.severidad, kind=q.tipo_alerta, state=q.estado, lim=q.limite, offset=q.offset).mappings()
        return [dict(json.loads(r['detalle_json']) if isinstance(r['detalle_json'], str) else r['detalle_json'],
                     id=r['id'], estado=r['estado'], instalacion_id=str(q.instalacion_id), origen=q.origen) for r in rows]

    def update_alert(self, q, alert_id, state):
        row = one(self.c, '''SELECT id FROM alertas_predictivas WHERE id=:key
            AND instalacion_id=:installation AND origen=:origin FOR UPDATE''',
            key=alert_id, installation=q.instalacion_id, origin=q.origen)
        if not row:
            raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Alerta no disponible.')
        run(self.c, 'UPDATE alertas_predictivas SET estado=:state WHERE id=:key', state=state, key=alert_id)

    def disconnected_devices(self, q):
        # ultima_comunicacion es el estado actual, no una serie histórica consultable.
        if abs((datetime.now(timezone.utc) - q.hasta).total_seconds()) > 300:
            return []
        config = one(self.c, '''SELECT parametros_json FROM configuraciones WHERE instalacion_id=:id
            AND vigente_desde<=:end ORDER BY version DESC LIMIT 1''',
            id=q.instalacion_id, end=q.hasta.replace(tzinfo=None))
        if not config:
            return []
        data = config['parametros_json']
        if isinstance(data, str):
            data = json.loads(data)
        limit = data.get('desconexion_s')
        if not isinstance(limit, int) or limit <= 0:
            return []
        cutoff = (q.hasta - timedelta(seconds=limit)).replace(tzinfo=None)
        rows = run(self.c, '''SELECT id,uid,ultima_comunicacion FROM dispositivos_iot
            WHERE instalacion_id=:id AND origen=:origin AND estado IN ('activo','sin_conexion')
            AND ultima_comunicacion IS NOT NULL AND ultima_comunicacion<:cutoff
            ORDER BY id''', id=q.instalacion_id, origin=q.origen, cutoff=cutoff).mappings()
        return [dict(row, ultima_comunicacion=row['ultima_comunicacion'].replace(tzinfo=timezone.utc),
                     desconexion_s=limit) for row in rows]

    def save_incidents(self, q, result, disconnected):
        for item in incident_specs(result, disconnected, q.hasta):
            alert_id = one(self.c, '''INSERT INTO alertas
                (instalacion_id,tipo,origen,dispositivo_id,punto_id,nivel,mensaje,estado,dedup_key,evidencia_json)
                VALUES (:installation,:kind,:origin,:device,:point,:level,:message,'abierta',:dedup,CAST(:evidence AS JSONB))
                ON CONFLICT (instalacion_id,origen,dedup_key)
                DO UPDATE SET dedup_key=EXCLUDED.dedup_key RETURNING id''',
                installation=q.instalacion_id, kind=item['tipo'], origin=q.origen,
                device=item['dispositivo_id'], point=item['punto_id'], level=item['nivel'],
                message=item['mensaje'], dedup=item['dedup_key'],
                evidence=json.dumps(item['evidencia'], ensure_ascii=False, default=str))['id']
            run(self.c, '''INSERT INTO notificaciones(alerta_id,usuario_id,canal,estado)
                SELECT :alert,m.usuario_id,'web','pendiente' FROM membresias m
                JOIN instalaciones i ON i.organizacion_id=m.organizacion_id
                JOIN usuarios u ON u.id=m.usuario_id
                WHERE i.id=:installation AND m.activo=TRUE AND u.activo=TRUE
                ON CONFLICT (alerta_id,usuario_id,canal) DO NOTHING''',
                alert=alert_id, installation=q.instalacion_id)

    def incidents(self, q, alert_id=None):
        rows = run(self.c, '''SELECT id,tipo,nivel,mensaje,estado,dispositivo_id,punto_id,
            evidencia_json,creada_en,cerrada_en FROM alertas
            WHERE instalacion_id=:installation AND origen=:origin
            AND (CAST(:key AS BIGINT) IS NULL OR id=CAST(:key AS BIGINT))
            AND (CAST(:key AS BIGINT) IS NOT NULL OR (creada_en>=:start AND creada_en<:end))
            ORDER BY creada_en DESC,id DESC LIMIT :lim OFFSET :offset''',
            installation=q.instalacion_id, origin=q.origen, key=alert_id,
            start=q.desde.replace(tzinfo=None), end=q.hasta.replace(tzinfo=None) + timedelta(seconds=1),
            lim=1 if alert_id else q.limite, offset=0 if alert_id else q.offset).mappings()
        return [dict(row, creada_en=row['creada_en'].replace(tzinfo=timezone.utc),
                     cerrada_en=row['cerrada_en'].replace(tzinfo=timezone.utc) if row['cerrada_en'] else None,
                     instalacion_id=str(q.instalacion_id), origen=q.origen,
                     evidencia=json.loads(row['evidencia_json']) if isinstance(row['evidencia_json'], str) else row['evidencia_json'])
                for row in rows]

    def notifications(self, q, user_id):
        rows = run(self.c, '''SELECT n.id,n.estado,n.canal,a.id AS alerta_id,a.tipo,a.nivel,a.mensaje,
            a.estado AS alerta_estado,a.creada_en FROM notificaciones n
            JOIN alertas a ON a.id=n.alerta_id
            WHERE n.usuario_id=:user AND a.instalacion_id=:installation AND a.origen=:origin
            AND a.estado IN ('abierta','reconocida')
            ORDER BY a.creada_en DESC,n.id DESC LIMIT :lim OFFSET :offset''',
            user=user_id, installation=q.instalacion_id, origin=q.origen,
            lim=q.limite, offset=q.offset).mappings()
        return [dict(row, creada_en=row['creada_en'].replace(tzinfo=timezone.utc)) for row in rows]

    def incident_history(self, q, alert_id):
        rows = run(self.c, '''SELECT a.usuario_id,a.accion,a.fecha_utc FROM auditoria a
            JOIN instalaciones i ON i.organizacion_id=a.organizacion_id
            WHERE i.id=:installation AND a.entidad='alertas' AND a.entidad_id=:key
            ORDER BY a.fecha_utc,a.id''', installation=q.instalacion_id, key=str(alert_id)).mappings()
        return [dict(row, fecha_utc=row['fecha_utc'].replace(tzinfo=timezone.utc)) for row in rows]

    def update_incident(self, q, alert_id, state):
        row = one(self.c, '''SELECT id,estado FROM alertas WHERE id=:key AND instalacion_id=:installation
            AND origen=:origin FOR UPDATE''', key=alert_id, installation=q.instalacion_id, origin=q.origen)
        if not row:
            raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Alerta no disponible.')
        if row['estado'] == state:
            return False
        if row['estado'] not in ('abierta', 'reconocida') or (state == 'reconocida' and row['estado'] != 'abierta'):
            raise ServiceError(409, 'TRANSICION_INVALIDA', 'La alerta ya fue cerrada o no admite ese cambio.')
        run(self.c, '''UPDATE alertas SET estado=:state,
            cerrada_en=CASE WHEN :state IN ('resuelta','descartada') THEN CURRENT_TIMESTAMP(3) ELSE NULL END
            WHERE id=:key''', state=state, key=alert_id)
        return True
