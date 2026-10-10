import json
from contextlib import contextmanager
from datetime import timezone

from app.core.errors import ServiceError
from app.repositories.analytics import AnalyticsRepository
from app.repositories.auth import audit, one, run
from app.services.access import AccessService
from app.services.analytics.engine import analyze


class AnalyticsService(AccessService):
    @contextmanager
    def scope(self, user, q, write=False):
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c, user)
            installation = one(c, '''SELECT organizacion_id,zona_horaria FROM instalaciones
                WHERE id=:id AND activo=TRUE''', id=q.instalacion_id)
            if not installation:
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Instalación no disponible.')
            self.member(c, user, installation['organizacion_id'], ['administrador', 'operador'] if write else None)
            yield AnalyticsRepository(c), installation

    def calculate(self, user, q, persist=False):
        with self.scope(user, q, persist) as (repo, installation):
            rows = repo.dataset(q)
            result = analyze(rows, q.hasta, q.horizonte, installation['zona_horaria'], repo.thresholds(q))
            result.update(instalacion_id=str(q.instalacion_id), origen=q.origen)
            if persist:
                result['ejecucion_id'] = repo.save(q, result, rows)
                repo.save_incidents(q, result, repo.disconnected_devices(q))
            return result

    def alerts(self, user, q, alert_id=None):
        with self.scope(user, q) as (repo, _):
            if alert_id:
                q = q.model_copy(update={'severidad': None, 'tipo_alerta': None, 'estado': None, 'offset': 0})
            rows = repo.alerts(q, alert_id)
            if alert_id and not rows:
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Alerta no disponible.')
            return rows[0] if alert_id else {'datos': rows, 'limite': q.limite, 'offset': q.offset}

    def update(self, user, q, alert_id, state):
        with self.scope(user, q, True) as (repo, installation):
            repo.update_alert(q, alert_id, state)
            audit(repo.c, user['id'], 'analytics.alerta.' + state, 'alertas_predictivas', alert_id,
                  installation['organizacion_id'])
            return {'id': alert_id, 'estado': state}

    def incidents(self, user, q, alert_id=None):
        with self.scope(user, q) as (repo, _):
            rows = repo.incidents(q, alert_id)
            if alert_id and not rows:
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Alerta no disponible.')
            return rows[0] if alert_id else {'datos': rows, 'limite': q.limite, 'offset': q.offset}

    def notifications(self, user, q):
        with self.scope(user, q) as (repo, _):
            return {'datos': repo.notifications(q, user['id']), 'limite': q.limite, 'offset': q.offset}

    def incident_history(self, user, q, alert_id):
        with self.scope(user, q) as (repo, _):
            if not repo.incidents(q, alert_id):
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Alerta no disponible.')
            return {'datos': repo.incident_history(q, alert_id)}

    def incident_feedback(self,user,q,alert_id,feedback):
        with self.scope(user,q) as (repo,installation):
            alert=one(repo.c,'''SELECT id FROM alertas WHERE id=:alert AND instalacion_id=:installation
                AND origen=:origin''',alert=alert_id,installation=q.instalacion_id,origin=q.origen)
            if not alert:
                raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Alerta no disponible.')
            saved=one(repo.c,'''INSERT INTO retroalimentacion_alertas
                (alerta_id,usuario_id,etiqueta,evidencia_json)
                VALUES(:alert,:user,:label,CAST(:evidence AS JSONB)) RETURNING id,fecha_utc''',
                alert=alert_id,user=user['id'],label=feedback.etiqueta,
                evidence=json.dumps(feedback.evidencia,ensure_ascii=False,allow_nan=False))
            audit(repo.c,user['id'],'alerta.retroalimentacion_creada','alertas',alert_id,
                  installation['organizacion_id'],{'schema_version':1,'retroalimentacion_id':str(saved['id']),
                  'etiqueta':feedback.etiqueta})
            return {'id':str(saved['id']),'alerta_id':str(alert_id),'etiqueta':feedback.etiqueta,
                    'evidencia':feedback.evidencia,'fecha_utc':saved['fecha_utc'].replace(tzinfo=timezone.utc)}

    def incident_feedback_history(self,user,q,alert_id):
        with self.scope(user,q) as (repo,_):
            if not one(repo.c,'''SELECT id FROM alertas WHERE id=:alert AND instalacion_id=:installation
                AND origen=:origin''',alert=alert_id,installation=q.instalacion_id,origin=q.origen):
                raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Alerta no disponible.')
            rows=run(repo.c,'''SELECT id,usuario_id,etiqueta,evidencia_json,fecha_utc
                FROM retroalimentacion_alertas WHERE alerta_id=:alert
                ORDER BY fecha_utc,id LIMIT :limit OFFSET :offset''',
                alert=alert_id,limit=q.limite,offset=q.offset).mappings().all()
            return {'datos':[{'id':str(row['id']),'usuario_id':str(row['usuario_id']),
                'etiqueta':row['etiqueta'],'evidencia':row['evidencia_json'] if isinstance(row['evidencia_json'],dict)
                else json.loads(row['evidencia_json']),'fecha_utc':row['fecha_utc'].replace(tzinfo=timezone.utc)}
                for row in rows],'limite':q.limite,'offset':q.offset}

    def update_incident(self, user, q, alert_id, state):
        with self.scope(user, q, True) as (repo, installation):
            changed = repo.update_incident(q, alert_id, state)
            if changed:
                audit(repo.c, user['id'], 'alerta.operativa.' + state, 'alertas', alert_id,
                      installation['organizacion_id'])
            return {'id': alert_id, 'estado': state}
