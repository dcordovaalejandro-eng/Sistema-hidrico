"""Ejecución operativa separada de los procesos HTTP y de los datos simulados."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from app.models.analytics import AnalyticsQuery
from app.repositories.analytics import AnalyticsRepository
from app.services.analytics.engine import analyze


LOCK_NAME = 'hidrico:analytics:real'
REQUIRED_SCHEMA_VERSION = '009'


def validate_schema_version(version):
    if version != REQUIRED_SCHEMA_VERSION:
        raise RuntimeError(f'La base debe estar en esquema {REQUIRED_SCHEMA_VERSION} antes de programar analítica.')


def process_installation(connection, installation, now):
    query = AnalyticsQuery(instalacion_id=installation['id'], origen='real',
                           desde=now - timedelta(days=14), hasta=now, horizonte=24)
    repository = AnalyticsRepository(connection)
    rows = repository.dataset(query)
    disconnected = repository.disconnected_devices(query)
    if not rows and not disconnected:
        return False
    result = analyze(rows, query.hasta, query.horizonte,
                     installation['zona_horaria'], repository.thresholds(query))
    result.update(instalacion_id=str(query.instalacion_id), origen='real')
    repository.save(query, result, rows)
    repository.save_incidents(query, result, disconnected)
    return True


def run_once(engine, now=None):
    """Una pasada; lock de sesión impide dos programadores concurrentes."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('now requiere zona horaria')
    now = now.astimezone(timezone.utc)
    with engine.connect() as lock_connection:
        acquired = lock_connection.execute(text('SELECT pg_try_advisory_lock(hashtext(:name))'),
                                           {'name': LOCK_NAME}).scalar_one()
        if not acquired:
            return {'estado': 'ocupado', 'procesadas': 0, 'omitidas': 0, 'errores': []}
        try:
            with engine.connect() as connection:
                version = connection.execute(text('SELECT MAX(version) FROM esquema_versiones')).scalar_one()
                validate_schema_version(version)
                installations = connection.execute(text('''SELECT i.id,i.zona_horaria FROM instalaciones i
                    JOIN organizaciones o ON o.id=i.organizacion_id
                    WHERE i.activo=TRUE AND o.activo=TRUE AND EXISTS (
                        SELECT 1 FROM dispositivos_iot d WHERE d.instalacion_id=i.id
                        AND d.origen='real' AND d.estado<>'revocado') ORDER BY i.id''')).mappings().all()
            outcome = {'estado': 'completado', 'procesadas': 0, 'omitidas': 0, 'errores': []}
            for installation in installations:
                try:
                    with engine.begin() as connection:
                        processed = process_installation(connection, installation, now)
                    outcome['procesadas' if processed else 'omitidas'] += 1
                except Exception:
                    # No registrar datos sensibles ni SQL; reportar sólo instalación y continuar.
                    outcome['errores'].append(str(installation['id']))
            if outcome['errores']:
                outcome['estado'] = 'parcial'
            return outcome
        finally:
            lock_connection.execute(text('SELECT pg_advisory_unlock(hashtext(:name))'), {'name': LOCK_NAME})
