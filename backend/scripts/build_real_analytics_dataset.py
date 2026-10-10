"""Exporta telemetría física autorizada a artefactos analíticos inmutables."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))

from app.core.config import Settings
from app.repositories.database import create_database_engine
from app.services.analytics.processing import build_pipeline, encode, stamp


VERSION = 'physical-postgresql-export-1.0.0'
QUERY = '''SELECT i.id AS instalacion_id, i.organizacion_id, p.id AS punto_id, s.id AS sensor_id,
       m.magnitud AS variable,
       CASE WHEN msg.reloj_valido THEN m.capturado_en ELSE NULL END AS timestamp,
       msg.recibido_en AS available_at, m.valor, m.calidad, m.contador_epoch,
       m.calibracion_id, msg.reloj_valido
FROM mediciones m
JOIN mensajes_iot msg ON msg.id=m.mensaje_id AND msg.dispositivo_id=m.dispositivo_id
JOIN dispositivos_iot d ON d.id=m.dispositivo_id
JOIN sensores s ON s.id=m.sensor_id AND s.dispositivo_id=m.dispositivo_id
JOIN puntos_medicion p ON p.id=s.punto_id
JOIN instalaciones i ON i.id=d.instalacion_id
WHERE i.organizacion_id=:organization_id AND i.id=:installation_id
  AND d.origen='real' AND msg.origen='real' AND msg.tipo='telemetria'
  AND msg.recibido_en<=:snapshot
  AND (CAST(:sensor_id AS BIGINT) IS NULL OR s.id=CAST(:sensor_id AS BIGINT))
  AND ((msg.reloj_valido=TRUE AND m.capturado_en>=:start AND m.capturado_en<=:end)
    OR (msg.reloj_valido=FALSE AND msg.recibido_en>=:start AND msg.recibido_en<=:end))
ORDER BY m.capturado_en NULLS FIRST, s.id, m.id'''


def _sql_utc(value):
    return stamp(value).replace(tzinfo=None)


def _aware_utc(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def read_rows(connection, *, organization_id, installation_id, sensor_id, start, end, snapshot):
    """Stream only one authorized real installation; never persists source rows."""
    params = {'organization_id': organization_id, 'installation_id': installation_id,
              'sensor_id': sensor_id,
              'start': _sql_utc(start), 'end': _sql_utc(end), 'snapshot': _sql_utc(snapshot)}
    result = connection.execution_options(stream_results=True, yield_per=5000).execute(text(QUERY), params)
    for source in result.mappings():
        yield {
            'instalacion_id': str(source['instalacion_id']),
            'origen': 'real',
            'punto_id': str(source['punto_id']),
            'sensor_id': str(source['sensor_id']),
            'variable': source['variable'],
            'timestamp': _aware_utc(source['timestamp']) if source['timestamp'] else None,
            'available_at': _aware_utc(source['available_at']),
            'valor': source['valor'],
            'calidad': source['calidad'],
            'contador_epoch': source['contador_epoch'],
            'calibracion_id': str(source['calibracion_id']) if source['calibracion_id'] is not None else None,
        }


def export(connection, *, organization_id, installation_id, start, end, snapshot,
           authorization_ref, output, cadence_seconds, sensor_id=None, granularities=None):
    start, end, snapshot = stamp(start), stamp(end), stamp(snapshot)
    if (type(organization_id) is not int or organization_id <= 0
            or type(installation_id) is not int or installation_id <= 0):
        raise ValueError('Se requieren IDs positivos de organización e instalación.')
    if not isinstance(authorization_ref, str) or not authorization_ref.strip() or len(authorization_ref) > 200:
        raise ValueError('La referencia de autorización es obligatoria (1–200 caracteres).')
    if sensor_id is not None and (type(sensor_id) is not int or sensor_id <= 0):
        raise ValueError('El ID del sensor debe ser positivo.')
    rows = read_rows(connection, organization_id=organization_id, installation_id=installation_id,
                     sensor_id=sensor_id,
                     start=start, end=end, snapshot=snapshot)
    result = build_pipeline(rows, start=start, end=end,
                            cadence_seconds=cadence_seconds, granularities=granularities)
    query_hash = hashlib.sha256(QUERY.encode('utf-8')).hexdigest()
    auth_hash = hashlib.sha256(authorization_ref.strip().encode('utf-8')).hexdigest()
    source = {'export_version': VERSION, 'query_sha256': query_hash,
              'organization_id': str(organization_id), 'installation_id': str(installation_id),
              'sensor_id': str(sensor_id) if sensor_id is not None else None,
              'cadence_seconds': cadence_seconds,
              'snapshot_cutoff_utc': snapshot.isoformat(timespec='milliseconds').replace('+00:00', 'Z'),
              'authorization_reference_sha256': auth_hash}
    manifest = result['manifest']
    manifest.update(origen='real', source_kind='postgresql_mediciones', source=source,
                    source_dataset_id=hashlib.sha256(encode([manifest['source_hash'], source]).encode()).hexdigest())
    payloads = {name + '.jsonl': ''.join(encode(row) + '\n' for row in result[name]).encode('utf-8')
                for name in ('agregados', 'forecasting', 'anomalias', 'rechazos')}
    manifest['files'] = {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                         for name, data in payloads.items()}
    target = Path(output)
    target.mkdir(parents=True, exist_ok=False)
    for name, data in payloads.items():
        (target / name).write_bytes(data)
    (target / 'manifest.json').write_bytes((encode(manifest) + '\n').encode('utf-8'))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--organizacion-id', type=int, required=True)
    parser.add_argument('--instalacion-id', type=int, required=True)
    parser.add_argument('--sensor-id', type=int, help='Limita el extracto a un sensor autorizado')
    parser.add_argument('--cadencia-segundos', type=int, required=True,
                        help='Cadencia documentada del firmware/configuración de origen; no se infiere')
    parser.add_argument('--inicio-utc', required=True, help='ISO 8601, 05:00 UTC, incluye 24 h de calentamiento')
    parser.add_argument('--fin-utc', required=True, help='ISO 8601, 05:00 UTC; ventana máxima 42 días')
    parser.add_argument('--snapshot-utc', required=True, help='Corte fijo de recepción para reproducir el extracto')
    parser.add_argument('--autorizacion-ref', required=True, help='Referencia no secreta; el manifiesto guarda solo su SHA-256')
    parser.add_argument('--output', type=Path, required=True, help='Directorio nuevo; no se sobrescribe')
    parser.add_argument('--granularidad', choices=('minuto', 'hora', 'dia'), action='append')
    args = parser.parse_args()
    engine = None
    try:
        settings = Settings()
        engine = create_database_engine(settings)
        with engine.connect() as connection:
            connection.commit()
            with connection.begin():
                connection.exec_driver_sql('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
                versions = list(connection.execute(text('SELECT version FROM esquema_versiones ORDER BY version')).scalars())
                if versions != [f'{index:03}' for index in range(1, 10)]:
                    raise ValueError('Se requiere el esquema PostgreSQL 001–009.')
                manifest = export(connection, organization_id=args.organizacion_id,
                                  installation_id=args.instalacion_id,
                                  start=stamp(args.inicio_utc), end=stamp(args.fin_utc),
                                  snapshot=stamp(args.snapshot_utc), authorization_ref=args.autorizacion_ref,
                                  output=args.output, cadence_seconds=args.cadencia_segundos,
                                  sensor_id=args.sensor_id, granularities=args.granularidad)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'No se completó la exportación analítica: {exc}\n')
    finally:
        if engine is not None:
            engine.dispose()
    print(encode(manifest))


if __name__ == '__main__':
    main()
