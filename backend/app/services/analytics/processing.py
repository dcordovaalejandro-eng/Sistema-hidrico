"""Hito 12: preparación offline versionada, sin entrenamiento ni escrituras SQL."""
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone

VERSION = 'pipeline-1.0.0'
FIELDS = ('instalacion_id', 'origen', 'punto_id', 'sensor_id', 'variable')
VARIABLES = {'caudal_lmin', 'contador_l', 'nivel_cm', 'presion_kpa', 'ph', 'turbidez_ntu'}
UNITS = dict(caudal_lmin='L/min', consumo_l='L', nivel_cm='cm', presion_kpa='kPa', ph='pH', turbidez_ntu='NTU')
STEPS = {'minuto': 60, 'hora': 3600, 'dia': 86400}


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def stamp(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError('Se requiere timestamp con zona horaria explícita.')
    return value.astimezone(timezone.utc)


def iso(value):
    return value.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def build_pipeline(rows, *, start, end, cadence_seconds, max_buckets=1000000):
    """Cadencia fija conocida. Ventana de días completos Lima; incluye contador en end.

    Medias puntuales no implican integración de caudal. Consumo proviene únicamente
    de deltas de contador consecutivos; no suma sensores ni rellena huecos.
    """
    start, end = stamp(start), stamp(end)
    if (end <= start or end - start > timedelta(days=31)
            or any((t.hour != 5 or t.minute or t.second or t.microsecond) for t in (start, end))):
        raise ValueError('Ventana de 1–31 días completos de Lima (05:00 UTC).')
    if type(cadence_seconds) is not int or not 1 <= cadence_seconds <= 3600 or 3600 % cadence_seconds:
        raise ValueError('Cadencia entera de 1–3600 segundos, divisora de una hora.')
    groups, rejects = defaultdict(dict), []
    duplicates = 0
    count = 0
    for index, source in enumerate(rows):
        count += 1
        if count > 1000000:
            raise ValueError('Máximo un millón de lecturas por ejecución.')
        try:
            if not isinstance(source, dict):
                raise ValueError('fila_no_objeto')
            key = tuple(str(source.get(k, '')) for k in FIELDS)
            if any(not v or v == 'None' for v in key) or key[1] not in ('real', 'simulado') or key[4] not in VARIABLES:
                raise ValueError('identidad_o_variable_invalida')
            t = stamp(source.get('timestamp'))
            if not start <= t <= end or (t == end and key[4] != 'contador_l'):
                raise ValueError('fuera_de_ventana')
            if (t - start).total_seconds() % cadence_seconds:
                raise ValueError('fuera_de_cadencia')
            quality, value = source.get('calidad'), source.get('valor')
            if quality not in ('valida', 'sospechosa', 'invalida', 'sin_dato'):
                raise ValueError('calidad_desconocida')
            good = (quality == 'valida' and type(value) in (int, float)
                    and math.isfinite(value) and value >= 0 and (key[4] != 'ph' or value <= 14))
            epoch = source.get('contador_epoch')
            if key[4] == 'contador_l' and (type(epoch) is not int or not 0 <= epoch <= 4294967295):
                good = False
            record = {'valor': float(value) if good else None, 'calidad': quality,
                      'epoch': epoch if type(epoch) is int else None,
                      'calibracion_id': str(source.get('calibracion_id', ''))}
            if t in groups[key]:
                if groups[key][t] != record:
                    raise ValueError('duplicado_conflictivo')
                duplicates += 1
                continue
            groups[key][t] = record
            if not good:
                rejects.append({'fila': index, 'codigo': 'lectura_no_utilizable'})
        except (ValueError, TypeError, OverflowError) as exc:
            if str(exc) == 'duplicado_conflictivo':
                # No elegir arbitrariamente uno de dos valores incompatibles.
                raise ValueError('Dos lecturas incompatibles para la misma serie y timestamp.') from None
            rejects.append({'fila': index, 'codigo': str(exc) if isinstance(exc, ValueError) else 'formato_invalido'})
    seconds = int((end - start).total_seconds())
    if len(groups) * sum(seconds // step for step in STEPS.values()) > max_buckets:
        raise ValueError('Demasiados intervalos; reducir ventana o series.')
    aggregates, forecasting, anomalies = [], [], []
    normalized = []
    for key, observations in sorted(groups.items()):
        identity = dict(zip(FIELDS, key))
        is_counter = key[4] == 'contador_l'
        output_identity = {**identity, 'variable': 'consumo_l' if is_counter else key[4]}
        normalized.extend({**identity, 'timestamp': iso(t), **r} for t, r in sorted(observations.items()))
        hourly = []
        for granularity, step in STEPS.items():
            buckets = [{'sum': 0., 'valid': 0, 'received': 0, 'covered': 0., 'estimated': False}
                       for _ in range(seconds // step)]
            if is_counter:
                ordered = sorted(observations.items())
                for (a, ra), (b, rb) in zip(ordered, ordered[1:]):
                    duration = (b - a).total_seconds()
                    if (ra['valor'] is None or rb['valor'] is None or duration != cadence_seconds
                            or ra['epoch'] != rb['epoch'] or rb['valor'] < ra['valor']
                            or ra['calibracion_id'] != rb['calibracion_id']):
                        continue
                    delta = rb['valor'] - ra['valor']
                    cursor = a
                    while cursor < b:
                        position = int((cursor - start).total_seconds() // step)
                        stop = min(b, start + timedelta(seconds=(position + 1) * step))
                        span = (stop - cursor).total_seconds()
                        bucket = buckets[position]
                        bucket['sum'] += delta * span / duration
                        bucket['covered'] += span
                        bucket['estimated'] |= span < duration
                        cursor = stop
            else:
                for t, record in observations.items():
                    bucket = buckets[int((t - start).total_seconds() // step)]
                    bucket['received'] += 1
                    if record['valor'] is not None:
                        bucket['sum'] += record['valor']
                        bucket['valid'] += 1
            for i, bucket in enumerate(buckets):
                t = start + timedelta(seconds=i * step)
                # Conteo de slots realmente esperados, incluso cuando la cadencia
                # es más lenta que un minuto. Nunca inventar muestras intermedias.
                expected = ((i + 1) * step + cadence_seconds - 1) // cadence_seconds - (i * step + cadence_seconds - 1) // cadence_seconds
                coverage = (bucket['covered'] / step if is_counter else
                            bucket['valid'] / expected if expected else None)
                has_value = bucket['covered'] > 0 if is_counter else bucket['valid'] > 0
                quality = ('sin_resolucion' if coverage is None else 'sin_datos' if not has_value
                           else 'parcial' if coverage < 1 else 'estimado' if bucket['estimated'] else 'completo')
                row = {**output_identity, 'inicio_utc': iso(t), 'fin_utc': iso(t + timedelta(seconds=step)),
                       'granularidad': granularity, 'unidad': UNITS[output_identity['variable']],
                       'valor': (bucket['sum'] if is_counter else bucket['sum'] / bucket['valid']) if has_value else None,
                       'cobertura': coverage, 'calidad': quality,
                       'muestras_esperadas': None if is_counter else expected,
                       'muestras_validas': None if is_counter else bucket['valid'],
                       'muestras_recibidas': None if is_counter else bucket['received'],
                       'metodo': 'delta_totalizador_prorrateado' if is_counter else 'media_muestras',
                       'version_calculo': VERSION}
                aggregates.append(row)
                if granularity == 'hora':
                    hourly.append(row)
        # Features X(t) usan exclusivamente intervalos < t. y(t) es la hora objetivo.
        for i, row in enumerate(hourly):
            def past(offset):
                r = hourly[i - offset] if i >= offset else None
                return r['valor'] if r and r['cobertura'] == 1 else None
            previous24 = [past(j) for j in range(1, 25)]
            local = stamp(row['inicio_utc']) - timedelta(hours=5)
            features = {'hora_local': local.hour, 'dia_semana': local.weekday(),
                        'fin_semana': local.weekday() >= 5, 'lag_1h': past(1), 'lag_24h': past(24),
                        'media_24h': sum(previous24) / 24 if all(v is not None for v in previous24) else None}
            partition = 'train' if i < len(hourly) * .7 else 'validation' if i < len(hourly) * .85 else 'test'
            base = {**output_identity, 'objetivo_inicio': row['inicio_utc'], 'objetivo_fin': row['fin_utc'],
                    'features_disponibles_en': row['inicio_utc'], 'features': features, 'particion': partition}
            forecasting.append({**base, 'objetivo': row['valor'], 'cobertura': row['cobertura'],
                                'apto': row['cobertura'] == 1 and all(features[k] is not None for k in ('lag_1h', 'lag_24h', 'media_24h'))})
            anomalies.append({**base, 'observado': row['valor'], 'calidad': row['calidad'],
                              'cobertura': row['cobertura'], 'disponible_en': row['fin_utc']})
    source_hash = hashlib.sha256(encode(normalized).encode()).hexdigest()
    return {'manifest': {'version': VERSION, 'source_hash': source_hash,
                         'start': iso(start), 'end': iso(end), 'cadence_seconds': cadence_seconds,
                         'zona_horaria': 'America/Lima', 'series': len(groups), 'input_rows': count,
                         'duplicates': duplicates, 'rejected_rows': len(rejects),
                         'aggregate_count': len(aggregates), 'forecast_count': len(forecasting),
                         'anomaly_count': len(anomalies)},
            'agregados': aggregates, 'forecasting': forecasting, 'anomalias': anomalies,
            'rechazos': rejects}
