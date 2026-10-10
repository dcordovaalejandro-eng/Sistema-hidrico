"""Hito 12: preparación offline versionada, sin entrenamiento ni escrituras SQL."""
import hashlib
import json
import math
from bisect import bisect_right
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


def _availability_prefix(events):
    events = sorted(events, key=lambda event: event[0])
    available, values = [], [0.0]
    for received, value in events:
        available.append(received)
        values.append(values[-1] + value)
    return available, values


def _asof_hourly(observations, start, end, cadence_seconds, counter):
    """Build per-hour features at each cutoff using only readings received by then."""
    count = int((end - start).total_seconds() // 3600)
    events = [[] for _ in range(count)]
    if counter:
        ordered = sorted(observations.items())
        for (a, ra), (b, rb) in zip(ordered, ordered[1:]):
            duration = (b - a).total_seconds()
            if (ra['valor'] is None or rb['valor'] is None or duration != cadence_seconds
                    or ra['epoch'] != rb['epoch'] or rb['valor'] < ra['valor']
                    or ra['calibracion_id'] != rb['calibracion_id']):
                continue
            available_at = max(ra['available_at'], rb['available_at'])
            cursor = a
            delta = rb['valor'] - ra['valor']
            while cursor < b:
                position = int((cursor - start).total_seconds() // 3600)
                if not 0 <= position < count:
                    break
                stop = min(b, start + timedelta(seconds=(position + 1) * 3600))
                span = (stop - cursor).total_seconds()
                events[position].append((available_at, delta * span / duration, span))
                cursor = stop
    else:
        for timestamp, record in observations.items():
            position = int((timestamp - start).total_seconds() // 3600)
            if 0 <= position < count and record['valor'] is not None:
                events[position].append((record['available_at'], record['valor'], 1))

    prefixes = []
    for bucket in events:
        if counter:
            ordered = sorted(bucket, key=lambda event: event[0])
            available, values, coverage = [], [0.0], [0.0]
            for received, value, span in ordered:
                available.append(received)
                values.append(values[-1] + value)
                coverage.append(coverage[-1] + span)
            prefixes.append((available, values, coverage))
        else:
            available, values = _availability_prefix((received, value) for received, value, _ in bucket)
            prefixes.append((available, values, None))

    expected = 3600 // cadence_seconds
    snapshots = []
    for index in range(count):
        cutoff = start + timedelta(hours=index)
        def past(offset):
            bucket_index = index - offset
            if bucket_index < 0:
                return None
            available, values, coverage = prefixes[bucket_index]
            visible = bisect_right(available, cutoff)
            if counter:
                if coverage[visible] < 3600 - 1e-9:
                    return None
                return values[visible]
            if visible != expected:
                return None
            return values[visible] / visible if visible else None
        lags = [past(offset) for offset in range(1, 25)]
        snapshots.append({'lag_1h': lags[0], 'lag_24h': lags[23],
                          'media_24h': sum(lags) / 24 if all(value is not None for value in lags) else None})
    return snapshots


def build_pipeline(rows, *, start, end, cadence_seconds, max_buckets=1000000, granularities=None):
    """Cadencia fija conocida. Ventana de días completos Lima; incluye contador en end.

    Medias puntuales no implican integración de caudal. Consumo proviene únicamente
    de deltas de contador consecutivos; no suma sensores ni rellena huecos.
    """
    start, end = stamp(start), stamp(end)
    if (end <= start or end - start > timedelta(days=42)
            or any((t.hour != 5 or t.minute or t.second or t.microsecond) for t in (start, end))):
        raise ValueError('Ventana de 1–42 días completos de Lima (05:00 UTC).')
    if type(cadence_seconds) is not int or not 1 <= cadence_seconds <= 3600 or 3600 % cadence_seconds:
        raise ValueError('Cadencia entera de 1–3600 segundos, divisora de una hora.')
    if granularities is None:
        selected_steps = STEPS
    else:
        granularities = tuple(granularities)
        if (not granularities or len(set(granularities)) != len(granularities)
                or any(value not in STEPS for value in granularities) or 'hora' not in granularities):
            raise ValueError('Seleccione granularidades únicas de minuto/hora/dia e incluya hora.')
        selected_steps = {name: step for name, step in STEPS.items() if name in granularities}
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
            available_at = stamp(source.get('available_at', t))
            if not start <= t <= end or (t == end and key[4] != 'contador_l'):
                raise ValueError('fuera_de_ventana')
            if (t - start).total_seconds() % cadence_seconds:
                raise ValueError('fuera_de_cadencia')
            quality, value = source.get('calidad'), source.get('valor')
            if quality not in ('valida', 'sospechosa', 'invalida', 'sin_dato'):
                raise ValueError('calidad_desconocida')
            good = (quality == 'valida' and type(value) in (int, float)
                    and math.isfinite(value) and value >= 0 and (key[4] != 'ph' or value <= 14))
            calibration_id = source.get('calibracion_id')
            if key[1] == 'real' and quality in ('valida', 'sospechosa') and not calibration_id:
                raise ValueError('calibracion_ausente')
            epoch = source.get('contador_epoch')
            if key[4] == 'contador_l' and (type(epoch) is not int or not 0 <= epoch <= 4294967295):
                good = False
            record = {'valor': float(value) if good else None, 'calidad': quality,
                      'epoch': epoch if type(epoch) is int else None,
                      'calibracion_id': str(source.get('calibracion_id', '')),
                      'available_at': available_at}
            if t in groups[key]:
                existing = groups[key][t]
                comparable = ('valor', 'calidad', 'epoch', 'calibracion_id')
                if any(existing[field] != record[field] for field in comparable):
                    raise ValueError('duplicado_conflictivo')
                existing['available_at'] = min(existing['available_at'], available_at)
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
    if len(groups) * sum(seconds // step for step in selected_steps.values()) > max_buckets:
        raise ValueError('Demasiados intervalos; reducir ventana o series.')
    aggregates, forecasting, anomalies = [], [], []
    normalized = []
    for key, observations in sorted(groups.items()):
        identity = dict(zip(FIELDS, key))
        is_counter = key[4] == 'contador_l'
        output_identity = {**identity, 'variable': 'consumo_l' if is_counter else key[4]}
        normalized.extend({**identity, 'timestamp': iso(t), **{**r, 'available_at': iso(r['available_at'])}}
                          for t, r in sorted(observations.items()))
        hourly = []
        for granularity, step in selected_steps.items():
            bucket_count = seconds // step
            latest_availability = [None] * bucket_count
            for observed_at, record in observations.items():
                position = int((observed_at - start).total_seconds() // step)
                if is_counter and observed_at == end and position == bucket_count:
                    position -= 1
                if not 0 <= position < bucket_count:
                    continue
                prior = latest_availability[position]
                if prior is None or record['available_at'] > prior:
                    latest_availability[position] = record['available_at']
            buckets = [{'sum': 0., 'valid': 0, 'received': 0, 'covered': 0., 'estimated': False}
                       for _ in range(bucket_count)]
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
                latest = latest_availability[i]
                label_available = max(t + timedelta(seconds=step), latest) if latest else t + timedelta(seconds=step)
                row = {**output_identity, 'inicio_utc': iso(t), 'fin_utc': iso(t + timedelta(seconds=step)),
                       'disponible_en': iso(label_available),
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
        # Features X(t) usan datos recibidos hasta el corte t, no una reconstrucción
        # retrospectiva que pudiera incluir lecturas tardías.
        asof_features = _asof_hourly(observations, start, end, cadence_seconds, is_counter)
        for i, row in enumerate(hourly):
            local = stamp(row['inicio_utc']) - timedelta(hours=5)
            features = {'hora_local': local.hour, 'dia_semana': local.weekday(),
                        'fin_semana': local.weekday() >= 5, **asof_features[i]}
            partition = 'train' if i < len(hourly) * .7 else 'validation' if i < len(hourly) * .85 else 'test'
            base = {**output_identity, 'objetivo_inicio': row['inicio_utc'], 'objetivo_fin': row['fin_utc'],
                    'features_disponibles_en': row['inicio_utc'], 'objetivo_disponible_en': row['disponible_en'],
                    'features': features, 'particion': partition}
            forecasting.append({**base, 'objetivo': row['valor'], 'cobertura': row['cobertura'],
                                'apto': row['cobertura'] == 1 and all(features[k] is not None for k in ('lag_1h', 'lag_24h', 'media_24h'))})
            anomalies.append({**base, 'observado': row['valor'], 'calidad': row['calidad'],
                              'cobertura': row['cobertura'], 'disponible_en': row['disponible_en']})
    source_hash = hashlib.sha256(encode(normalized).encode()).hexdigest()
    return {'manifest': {'version': VERSION, 'source_hash': source_hash,
                         'start': iso(start), 'end': iso(end), 'cadence_seconds': cadence_seconds,
                         'zona_horaria': 'America/Lima', 'series': len(groups), 'input_rows': count,
                         'granularidades': list(selected_steps),
                         'duplicates': duplicates, 'rejected_rows': len(rejects),
                         'feature_availability': 'available_at_as_of_origin',
                         'availability_default_assumption': 'timestamp_when_available_at_is_missing',
                         'aggregate_count': len(aggregates), 'forecast_count': len(forecasting),
                         'anomaly_count': len(anomalies)},
            'agregados': aggregates, 'forecasting': forecasting, 'anomalias': anomalies,
            'rechazos': rejects}
