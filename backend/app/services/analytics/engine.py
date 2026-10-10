"""Baseline v1: ventanas horarias completas, sin interpolar huecos ni mezclar sensores."""
from collections import defaultdict
from datetime import timedelta, timezone
from math import isfinite, sqrt
from statistics import mean, pstdev
from zoneinfo import ZoneInfo

from app.models.analytics import PredictiveAlert, Thresholds

MODEL = 'baseline-horario-v1'
MIN_PROMOTION_ORIGINS = 24
MIN_PROMOTION_MAE_IMPROVEMENT = 0.10
MAX_PROMOTION_RELATIVE_BIAS = 0.10


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def hourly(rows):
    groups = defaultdict(list)
    for r in rows:
        value = r['valor']
        if r['calidad'] != 'valida' or value is None or not isfinite(float(value)):
            continue
        t = utc(r['timestamp']).replace(minute=0, second=0, microsecond=0)
        groups[t].append(float(value))
    return sorted((t, mean(v)) for t, v in groups.items())


def features(series):
    if not series:
        return {}
    recent = series[-24:]
    x = [(t - recent[0][0]).total_seconds() / 3600 for t, _ in recent]
    y = [v for _, v in recent]
    denominator = sum((v - mean(x)) ** 2 for v in x)
    slope = sum((a - mean(x)) * (b - mean(y)) for a, b in zip(x, y)) / denominator if denominator else 0
    return {'promedio_movil': mean(y), 'desviacion_estandar': pstdev(y),
            'tendencia_por_hora': slope, 'ultimo': y[-1], 'muestras_horarias': len(series)}


def sufficient(series, end):
    # Tres días continuos, con al menos tres observaciones de cada hora local.
    if len(series) < 73 or not timedelta(0) <= end - series[-1][0] <= timedelta(hours=2):
        return False
    return all(b[0] - a[0] == timedelta(hours=1) for a, b in zip(series[-73:], series[-72:]))


def classify(actual, expected, sigma):
    delta = abs(actual - expected)
    if delta > max(abs(expected) * .5, sigma * 4, 1):
        return 'critico'
    if delta > max(abs(expected) * .25, sigma * 3, 1):
        return 'atipico'
    return 'normal'


def consumption_anomalies(series, zone, identity, origin):
    """Eventos observados: tres horas completas comparadas con historia previa."""
    if len(series) < 73:
        return []
    comparisons = []
    for offset in (2, 1, 0):
        prefix = series[:len(series) - offset] if offset else series
        pat = pattern(prefix, zone)
        if not pat or pat['categoria'] == 'normal' or pat['consumo_real'] <= pat['consumo_esperado']:
            return []
        comparisons.append({'inicio': pat['inicio'], 'observado_l': pat['consumo_real'],
                            'esperado_l': pat['consumo_esperado'],
                            'umbral_exceso_l': pat['umbral_atipico_l'],
                            'categoria': pat['categoria']})
    base = {**identity, 'origen': origin, 'inicio': comparisons[0]['inicio'],
            'fin': (series[-1][0] + timedelta(hours=1)).isoformat(),
            'duracion_min': 180, 'evidencia': {'horas': comparisons, 'regla': 'exceso_3_horas_v1'}}
    events = [{**base, 'tipo': 'consumo_alto',
               'mensaje': 'Consumo elevado durante tres horas; revisar demanda y programación.'}]
    if all(0 <= series[-3 + i][0].astimezone(zone).hour < 6 for i in range(3)):
        events.append({**base, 'tipo': 'consumo_nocturno',
                       'mensaje': 'Consumo nocturno elevado compatible con posible fuga; requiere inspección.'})
    return events


def continuous_flow_anomaly(raw, end, identity, origin, thresholds):
    """Flujo observado sin huecos grandes; una hora agregada no demuestra continuidad."""
    minimum = thresholds.flujo_min_lmin
    if minimum is None:
        return None
    maximum_gap = timedelta(seconds=thresholds.flujo_max_intervalo_s)
    run = []
    previous = None
    for row in sorted(raw, key=lambda item: utc(item['timestamp'])):
        timestamp = utc(row['timestamp'])
        if timestamp > end:
            continue
        value = row['valor']
        valid = row['calidad'] == 'valida' and value is not None and isfinite(float(value)) and float(value) >= minimum
        if not valid:
            run, previous = [], None
            continue
        if previous is not None and timestamp <= previous:
            continue  # Duplicados no aportan duración ni muestras.
        if previous is None or timestamp - previous > maximum_gap:
            run = []
        run.append((timestamp, float(value)))
        previous = timestamp
    if len(run) < 3 or not timedelta(0) <= end - run[-1][0] <= maximum_gap:
        return None
    duration = (run[-1][0] - run[0][0]).total_seconds() / 60
    if duration < thresholds.flujo_duracion_min:
        return None
    return {**identity, 'origen': origin, 'tipo': 'flujo_continuo',
            'inicio': run[0][0].isoformat(), 'fin': run[-1][0].isoformat(),
            'duracion_min': duration,
            'mensaje': 'Flujo continuo compatible con posible fuga o consumo sostenido; requiere inspección.',
            'evidencia': {'regla': 'flujo_continuo_v1', 'umbral_lmin': minimum,
                         'max_intervalo_s': thresholds.flujo_max_intervalo_s,
                         'muestras': len(run), 'min_observado_lmin': min(v for _, v in run),
                         'promedio_lmin': mean(v for _, v in run)}}


def pattern(series, zone):
    t, actual = series[-1]
    local_hour = t.astimezone(zone).hour
    history = [v for d, v in series[:-1] if d.astimezone(zone).hour == local_hour]
    if len(history) < 3:
        return None
    expected = mean(history)
    sigma = pstdev(history)
    by_hour, by_day, by_weekday = defaultdict(list), defaultdict(list), defaultdict(list)
    for d, v in series[:-1]:
        local = d.astimezone(zone)
        by_hour[local.hour].append(v)
        by_day[local.date()].append((local.hour, v))
        by_weekday[local.weekday()].append(v)
    daily = [sum(v for _, v in values) for values in by_day.values()
             if len(values) == 24 and len({h for h, _ in values}) == 24]
    night = [v for d, v in series[:-1] if d.astimezone(zone).hour < 6]
    return {'inicio': t.isoformat(), 'fin': (t + timedelta(hours=1)).isoformat(),
            'consumo_real': actual, 'consumo_esperado': expected,
            'desviacion': actual - expected,
            'desviacion_relativa': (actual - expected) / expected if expected else None,
            'categoria': classify(actual, expected, sigma),
            'umbral_atipico_l': max(abs(expected) * .25, sigma * 3, 1),
            'umbral_critico_l': max(abs(expected) * .5, sigma * 4, 1),
            'promedio_por_hora': {str(h): mean(v) for h, v in by_hour.items()},
            'promedio_diario_l': mean(daily) if daily else None,
            'promedio_horario_por_dia_semana': {str(k): mean(v) for k, v in by_weekday.items()},
            'pico_consumo_l': max(v for _, v in series),
            'consumo_nocturno_promedio_hora_l': mean(night) if night else None,
            'comparacion': [{'fecha': d.isoformat(), 'real': v,
                             'esperado': mean([n for dt, n in series if dt < d and dt.astimezone(zone).hour == d.astimezone(zone).hour])
                             if sum(dt < d and dt.astimezone(zone).hour == d.astimezone(zone).hour for dt, _ in series) >= 3 else None}
                            for d, v in series[-24:]]}


def estimate(train, target, variable, zone):
    history = [v for t, v in train if t.astimezone(zone).hour == target.astimezone(zone).hour]
    baseline = mean(history) if history else mean(v for _, v in train[-24:])
    f = features(train)
    h = (target - train[-1][0]).total_seconds() / 3600
    value = baseline if variable == 'consumo_l' else f['ultimo'] + f['tendencia_por_hora'] * h
    return max(0, min(14, value) if variable == 'ph' else value), baseline


def forecast(series, variable, horizon, zone, availability=None):
    # Backtest temporal al mismo horizonte; nunca utiliza observaciones futuras.
    errors, base_errors, relatives, base_relatives = [], [], [], []
    signed_errors, actuals = [], []
    for index in range(max(48, len(series) - 48), len(series) - horizon):
        target, real = series[index + horizon]
        train = series[:index + 1]
        if availability is not None:
            origin = series[index][0] + timedelta(hours=1)
            # A bucket is usable only when all of its contributing values existed.
            train = [(t, v) for t, v in train if availability[t] <= origin]
            # Keep the complete contiguous suffix; never bridge a late-data gap.
            for gap in range(len(train) - 1, 0, -1):
                if train[gap][0] - train[gap - 1][0] != timedelta(hours=1):
                    train = train[gap:]
                    break
            if len(train) < 48 or train[-1][0] != series[index][0]:
                continue
        predicted, baseline = estimate(train, target, variable, zone)
        errors.append(abs(predicted - real))
        base_errors.append(abs(baseline - real))
        signed_errors.append(predicted - real)
        actuals.append(real)
        if abs(real) > 1e-9:
            relatives.append(abs(predicted - real) / abs(real))
            base_relatives.append(abs(baseline - real) / abs(real))
    if len(errors) < 6:
        return None
    mae, baseline_mae = mean(errors), mean(base_errors)
    improvement = ((baseline_mae - mae) / baseline_mae
                   if baseline_mae > 1e-9 else 0.0)
    relative_bias = abs(mean(signed_errors)) / max(mean(abs(value) for value in actuals), 1e-9)
    # This is a conservative online screening rule, not proof of field performance.
    # Keep the established seasonal baseline unless the trend clears every gate.
    use_baseline = not (
        len(errors) >= MIN_PROMOTION_ORIGINS
        and improvement >= MIN_PROMOTION_MAE_IMPROVEMENT
        and relative_bias <= MAX_PROMOTION_RELATIVE_BIAS
    )
    error = baseline_mae if use_baseline else mae
    f = features(series)
    points = []
    for h in range(1, horizon + 1):
        target = series[-1][0] + timedelta(hours=h)
        estimated, baseline = estimate(series, target, variable, zone)
        estimated = baseline if use_baseline else estimated
        width = max(error * 2, f['desviacion_estandar'], abs(estimated) * .02, .01) * sqrt(1 + h / 24)
        lower, upper = max(0, estimated - width), estimated + width
        if variable == 'ph':
            lower, upper = min(14, lower), min(14, upper)
        points.append({'fecha_estimada': target.isoformat(), 'estimado': estimated,
                       'limite_inferior': lower, 'limite_superior': upper})
    return {**points[-1], 'horizonte': horizon, 'serie': points,
            'modelo': 'promedio_horario' if use_baseline else MODEL,
            'intervalo_metodo': 'banda_heuristica_no_calibrada',
            'metricas': {'mae': error, 'mae_tendencia': mae, 'mae_baseline': baseline_mae,
                         'error_relativo': mean(base_relatives if use_baseline else relatives) if relatives else None,
                         'error_relativo_tendencia': mean(relatives) if relatives else None,
                         'muestras_evaluacion': len(errors), 'horizonte_evaluado': horizon,
                         'mejora_relativa_mae_candidato': improvement,
                         'sesgo_relativo_candidato': relative_bias,
                         'minimo_origenes_promocion': MIN_PROMOTION_ORIGINS,
                         'promocion_candidato': 'aceptada_por_filtro_online' if not use_baseline else 'baseline_conservado'},
            'historial': [{'fecha': t.isoformat(), 'valor': v} for t, v in series[-48:]]}


def analyze(rows, end, horizon=24, timezone_name='America/Lima', thresholds=None):
    zone = ZoneInfo(timezone_name)
    thresholds = thresholds or Thresholds()
    groups = defaultdict(list)
    for row in rows:
        if row.get('available_at') is not None and utc(row['available_at']) > utc(end):
            continue
        groups[(str(row['punto_id']), str(row['sensor_id']) if row['sensor_id'] is not None else None, row['variable'])].append(row)
    result = {'estado': 'historial insuficiente', 'patrones': [], 'predicciones': [], 'alertas': [], 'anomalias': [],
              'features': [], 'series_insuficientes': [], 'modelo': MODEL,
              'umbrales': thresholds.model_dump(), 'zona_horaria': timezone_name}
    for (point, sensor, variable), raw in groups.items():
        series = [(t, v) for t, v in hourly(raw) if t + timedelta(hours=1) <= end]
        # Conservar únicamente el tramo continuo final para entrenamiento/evaluación.
        for index in range(len(series) - 1, 0, -1):
            if series[index][0] - series[index - 1][0] != timedelta(hours=1):
                series = series[index:]
                break
        identity = {'punto_id': point, 'sensor_id': sensor, 'variable': variable}
        origin = raw[0]['origen']
        if variable == 'caudal_lmin':
            event = continuous_flow_anomaly(raw, end, identity, origin, thresholds)
            if event:
                result['anomalias'].append(event)
        result['features'].append({**identity, **features(series),
                                   'observaciones': len(raw),
                                   'observaciones_validas': sum(r['calidad'] == 'valida' and r['valor'] is not None for r in raw),
                                   'origen': raw[0]['origen']})
        if not sufficient(series, end):
            result['series_insuficientes'].append(identity)
            continue
        pat = pattern(series, zone) if variable == 'consumo_l' else None
        if pat:
            result['patrones'].append({**identity, **pat})
            result['anomalias'].extend(consumption_anomalies(series, zone, identity, origin))
        availability = {}
        for row in raw:
            if row['calidad'] != 'valida' or row['valor'] is None or not isfinite(float(row['valor'])):
                continue
            bucket = utc(row['timestamp']).replace(minute=0, second=0, microsecond=0)
            available = max(bucket + timedelta(hours=1),
                            utc(row.get('available_at') or row['timestamp']))
            availability[bucket] = max(availability.get(bucket, available), available)
        prediction = forecast(series, variable, horizon, zone, availability)
        if not prediction:
            result['series_insuficientes'].append(identity)
            continue
        result['predicciones'].append({**identity, **prediction})
        lower, upper = prediction['limite_inferior'], prediction['limite_superior']
        risks = []
        if variable == 'nivel_cm' and thresholds.nivel_min_cm is not None and lower < thresholds.nivel_min_cm:
            risks.append(('nivel_bajo', 'Revisar abastecimiento: nivel bajo proyectado.', upper < thresholds.nivel_min_cm))
        if variable == 'presion_kpa' and thresholds.presion_min_kpa is not None and lower < thresholds.presion_min_kpa:
            risks.append(('presion_baja', 'Revisar bombas y red: presión baja proyectada.', upper < thresholds.presion_min_kpa))
        if variable == 'ph' and ((thresholds.ph_min is not None and lower < thresholds.ph_min) or (thresholds.ph_max is not None and upper > thresholds.ph_max)):
            risks.append(('calidad_agua', 'Verificar pH y calibración: proyección fuera del rango operativo.', False))
        if variable == 'turbidez_ntu' and thresholds.turbidez_max_ntu is not None and upper > thresholds.turbidez_max_ntu:
            risks.append(('calidad_agua', 'Verificar turbidez y tratamiento: proyección fuera del rango operativo.', lower > thresholds.turbidez_max_ntu))
        if pat and pat['categoria'] != 'normal' and pat['consumo_real'] > pat['consumo_esperado']:
            # Exigir persistencia: tres horas comparadas con su propio histórico.
            persist = all((p := pattern(series[:len(series)-i] if i else series, zone)) and p['categoria'] != 'normal'
                          and p['consumo_real'] > p['consumo_esperado'] for i in range(3))
            if persist:
                risks.append(('consumo_alto', 'Consumo elevado persistente; revisar demanda y programación.', pat['categoria'] == 'critico'))
                if series[-1][0].astimezone(zone).hour < 6:
                    risks.append(('fuga_posible', 'Consumo nocturno elevado persistente; inspeccionar posibles fugas. No es un diagnóstico.', False))
        # Errores de calidad sostenidos; no equiparar señal constante con avería.
        tail = sorted(raw, key=lambda r: r['timestamp'])[-5:]
        if len(tail) == 5 and sum(r['calidad'] != 'valida' for r in tail) >= 3:
            risks.append(('sensor_anomalo', 'Lecturas de calidad degradada; revisar sensor y conexión.', False))
        for kind, message, strong in risks:
            result['alertas'].append(PredictiveAlert(
                **identity, tipo_alerta=kind, mensaje=message,
                severidad=('critical' if horizon == 6 else 'high') if strong else 'medium',
                probabilidad=None, ventana_horas=horizon,
                fecha_estimada=prediction['fecha_estimada'], limite_inferior=lower,
                limite_superior=upper).model_dump(mode='json'))
    if result['predicciones'] or result['patrones'] or result['anomalias']:
        result['estado'] = 'parcial' if result['series_insuficientes'] else 'disponible'
    return result
