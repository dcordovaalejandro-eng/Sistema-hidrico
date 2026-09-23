"""SQL parametrizado; el servicio mantiene la autorización en la misma transacción."""
import hashlib
import json
from datetime import timedelta

from app.core.errors import ServiceError
from app.models.analytics import Thresholds
from app.repositories.auth import one, run


class AnalyticsRepository:
    def __init__(self, connection):
        self.c = connection

    def dataset(self, q):
        params = dict(id=q.instalacion_id, start=q.desde.replace(tzinfo=None),
                      end=q.hasta.replace(tzinfo=None), origin=q.origen)
        # Limite explícito: jamás calcular silenciosamente sobre historia truncada.
        rows = [dict(r) for r in run(self.c, '''SELECT m.capturado_en AS timestamp,
            s.punto_id, m.sensor_id, m.magnitud AS variable, m.valor, m.calidad,
            msg.origen, s.instalacion_id, m.id AS medicion_id, m.calibracion_id, m.contador_epoch
            FROM mediciones m JOIN sensores s ON s.id=m.sensor_id
            JOIN mensajes_iot msg ON msg.id=m.mensaje_id
            WHERE s.instalacion_id=:id AND s.activo=TRUE AND msg.origen=:origin
            AND msg.reloj_valido=TRUE AND m.capturado_en>=:start AND m.capturado_en<:end
            ORDER BY m.capturado_en,m.id LIMIT 100001''', **params).mappings()]
        consumption = [dict(r) for r in run(self.c, '''SELECT h.inicio_utc AS timestamp,
            h.punto_id, NULL AS sensor_id, 'consumo_l' AS variable, h.volumen_l AS valor,
            'valida' AS calidad, h.origen, p.instalacion_id, h.id AS agregado_id,
            h.metodo, h.version_calculo, h.cobertura
            FROM consumo_historico h JOIN puntos_medicion p ON p.id=h.punto_id
            WHERE p.instalacion_id=:id AND p.activo=TRUE AND h.origen=:origin
            AND h.granularidad='hora' AND h.calidad='completo' AND h.cobertura=1
            AND h.inicio_utc>=:start AND h.fin_utc<=:end
            AND TIMESTAMPDIFF(SECOND,h.inicio_utc,h.fin_utc)=3600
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
            VALUES (:key,:id,:origin,:start,:end,:model,:hash,:result)
            ON DUPLICATE KEY UPDATE id=id''', key=fingerprint, id=q.instalacion_id,
            origin=q.origen, start=q.desde.replace(tzinfo=None), end=q.hasta.replace(tzinfo=None),
            model=result['modelo'], hash=source_hash, result=json.dumps(result, ensure_ascii=False))
        for alert in result['alertas']:
            key = hashlib.sha256(json.dumps([q.instalacion_id, q.origen, alert], sort_keys=True).encode()).hexdigest()
            run(self.c, '''INSERT INTO alertas_predictivas
                (id,ejecucion_id,instalacion_id,origen,tipo_alerta,severidad,probabilidad,
                 fecha_estimada,estado,detalle_json)
                VALUES (:key,:execution,:id,:origin,:kind,:severity,:probability,:date,'activa',:detail)
                ON DUPLICATE KEY UPDATE id=id''', key=key, execution=fingerprint,
                id=q.instalacion_id, origin=q.origen, kind=alert['tipo_alerta'],
                severity=alert['severidad'], probability=alert['probabilidad'],
                date=alert['fecha_estimada'].replace('Z', '+00:00')[:19].replace('T', ' '),
                detail=json.dumps(alert, ensure_ascii=False))
        return fingerprint

    def alerts(self, q, alert_id=None):
        rows = run(self.c, '''SELECT id,estado,detalle_json FROM alertas_predictivas
            WHERE instalacion_id=:installation AND origen=:origin
            AND (:key IS NULL OR id=:key)
            AND (:key IS NOT NULL OR (fecha_estimada>=:start AND fecha_estimada<:end))
            AND (:severity IS NULL OR severidad=:severity)
            AND (:kind IS NULL OR tipo_alerta=:kind)
            AND (:state IS NULL OR estado=:state)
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
