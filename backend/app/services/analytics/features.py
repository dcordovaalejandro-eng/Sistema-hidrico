"""Deltas de totalizador: no sumar sensores redundantes, reinicios ni huecos."""
from collections import defaultdict
from datetime import timedelta
from math import isfinite

from app.services.analytics.engine import utc


def consumption_from_counters(rows, end):
    groups, point_sensors = defaultdict(list), defaultdict(set)
    for r in rows:
        if r['variable'] == 'contador_l':
            groups[r['sensor_id']].append(r)
            point_sensors[str(r['punto_id'])].add(r['sensor_id'])
    result = []
    for readings in groups.values():
        readings.sort(key=lambda r: r['timestamp'])
        if len(point_sensors[str(readings[0]['punto_id'])]) != 1:
            continue  # Requiere selección explícita de frontera de medición.
        buckets = defaultdict(lambda: [0., 0.])
        availability = {}
        for a, b in zip(readings, readings[1:]):
            if any(r['calidad'] != 'valida' or r['valor'] is None or not isfinite(float(r['valor'])) for r in (a, b)):
                continue
            seconds = (b['timestamp'] - a['timestamp']).total_seconds()
            delta = float(b['valor']) - float(a['valor'])
            if (not 0 < seconds <= 3600 or delta < 0
                    or a['contador_epoch'] != b['contador_epoch']
                    or a.get('calibracion_id') != b.get('calibracion_id')):
                continue
            t, finish = a['timestamp'], b['timestamp']
            while t < finish:
                hour = t.replace(minute=0, second=0, microsecond=0)
                stop = min(finish, hour + timedelta(hours=1))
                span = (stop - t).total_seconds()
                buckets[hour][0] += delta * span / seconds
                buckets[hour][1] += span
                available = max(utc(r.get('available_at') or r['timestamp']) for r in (a, b))
                availability[hour] = max(availability.get(hour, available), available)
                t = stop
        for t, (volume, coverage) in sorted(buckets.items()):
            if abs(coverage - 3600) < .001 and utc(t) + timedelta(hours=1) <= end:
                result.append({'timestamp': t, 'punto_id': readings[0]['punto_id'],
                               'sensor_id': None, 'variable': 'consumo_l', 'valor': volume,
                               'calidad': 'valida', 'origen': readings[0]['origen'],
                               'instalacion_id': readings[0]['instalacion_id'],
                               'metodo': 'totalizador_prorrateado', 'sensor_fuente': str(readings[0]['sensor_id']),
                               'version_calculo': 'deltas-v2', 'cobertura': 1.,
                               'available_at': availability[t]})
    return result
