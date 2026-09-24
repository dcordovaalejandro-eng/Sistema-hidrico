"""Pipeline básico para limpiar, validar y agrupar series analíticas.

Este módulo ofrece la base del Hito 12: normalizar lecturas, descartar registros
inválidos y preparar agregados hora/día que luego alimentan forecasting y alertas.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import isfinite
from statistics import mean
from zoneinfo import ZoneInfo

# Entrada versionada del hito 12; las funciones históricas de abajo se conservan
# por compatibilidad con la demo, sin atribuirles cobertura temporal.
from app.services.analytics.processing import build_pipeline  # noqa: F401


def _as_utc(value):
    if value is None:
        raise ValueError('timestamp requerido')
    dt = value
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_rows(rows):
    """Devuelve filas válidas y un resumen mínimo de calidad."""
    total = 0
    valid = []
    invalid = 0
    for row in rows or []:
        total += 1
        if row is None:
            invalid += 1
            continue
        value = row.get('valor')
        quality = row.get('calidad')
        if quality != 'valida' or value is None or not isfinite(float(value)):
            invalid += 1
            continue
        record = dict(row)
        record['timestamp'] = _as_utc(record['timestamp'])
        record['valor'] = float(value)
        valid.append(record)
    valid.sort(key=lambda item: item['timestamp'])
    return valid, {'total_rows': total, 'valid_rows': len(valid), 'invalid_rows': invalid}


def hourly_aggregate(rows, timezone_name='UTC'):
    """Agrupa la serie válida por hora UTC o por zona horaria local."""
    groups = defaultdict(list)
    zone = ZoneInfo(timezone_name)
    for row in rows:
        stamp = _as_utc(row['timestamp']).astimezone(zone)
        bucket = stamp.replace(minute=0, second=0, microsecond=0)
        groups[bucket].append(float(row['valor']))
    return [(bucket.astimezone(timezone.utc), mean(values)) for bucket, values in sorted(groups.items())]


def daily_aggregate(rows, timezone_name='UTC'):
    """Agrupa la serie por día local para comparar demanda operacional."""
    groups = defaultdict(list)
    zone = ZoneInfo(timezone_name)
    for row in rows:
        stamp = _as_utc(row['timestamp']).astimezone(zone)
        bucket = stamp.replace(hour=0, minute=0, second=0, microsecond=0)
        groups[bucket].append(float(row['valor']))
    return [(bucket.astimezone(timezone.utc), mean(values)) for bucket, values in sorted(groups.items())]


def build_analytic_dataset(rows, timezone_name='UTC'):
    """Prepara un dataset analítico compatible con la lógica del motor.

    Devuelve:
      {
        'series': {
          (punto_id, sensor_id, variable): {
             'rows': [...],
             'hourly': [(timestamp_utc, valor), ...],
             'daily': [(timestamp_utc, valor), ...]
          },
        },
        'summary': {
          'total_rows': ...,
          'valid_rows': ...,
          'invalid_rows': ...,
          'coverage': ...
        }
      }
    """
    valid, summary = normalize_rows(rows)
    groups = defaultdict(list)
    for row in valid:
        key = (
            str(row.get('punto_id')),
            str(row.get('sensor_id')) if row.get('sensor_id') is not None else None,
            row.get('variable'),
        )
        groups[key].append(row)

    series = {}
    for key, grouped_rows in groups.items():
        series[key] = {
            'rows': grouped_rows,
            'hourly': hourly_aggregate(grouped_rows, timezone_name),
            'daily': daily_aggregate(grouped_rows, timezone_name),
        }

    coverage = 1.0 if summary['total_rows'] == 0 else summary['valid_rows'] / summary['total_rows']
    summary['coverage'] = coverage
    return {'series': series, 'summary': summary}
