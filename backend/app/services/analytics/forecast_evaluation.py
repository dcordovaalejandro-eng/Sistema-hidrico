"""Evaluación offline y temporal de pronósticos horarios, sin dependencias ML."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from json import dumps
from math import ceil, cos, sin, pi, sqrt
from statistics import mean

VERSION = 'forecast-evaluation-v3'
MODELS = ('persistencia', 'promedio_24h', 'regresion_lineal', 'arbol_regresion')
HORIZONS = (6, 12, 24)


def _time(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else value
    if stamp.tzinfo is None:
        raise ValueError('Los timestamps deben incluir zona horaria.')
    return stamp.astimezone(timezone.utc)


def _solve(matrix, vector):
    """Eliminación Gauss-Jordan pequeña para ridge; sin numpy/scikit-learn."""
    size = len(vector)
    augmented = [list(matrix[i]) + [vector[i]] for i in range(size)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda row: abs(augmented[row][col]))
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        if abs(augmented[col][col]) < 1e-12:
            raise ValueError('Matriz singular en regresión.')
        scale = augmented[col][col]
        augmented[col] = [value / scale for value in augmented[col]]
        for row in range(size):
            if row != col:
                factor = augmented[row][col]
                augmented[row] = [a - factor * b for a, b in zip(augmented[row], augmented[col])]
    return [row[-1] for row in augmented]


def _linear_fit(rows):
    dimensions = len(rows[0]['x'])
    centers = [mean(row['x'][j] for row in rows) for j in range(dimensions)]
    scales = [max(sqrt(mean((row['x'][j] - centers[j]) ** 2 for row in rows)), 1.0)
              for j in range(dimensions)]
    design = [[1.0] + [(x - center) / scale for x, center, scale in zip(row['x'], centers, scales)]
              for row in rows]
    normal = [[sum(x[i] * x[j] for x in design) + (1.0 if i == j and i else 0.0)
               for j in range(dimensions + 1)] for i in range(dimensions + 1)]
    target = [sum(x[i] * row['y'] for x, row in zip(design, rows)) for i in range(dimensions + 1)]
    coefficients = _solve(normal, target)
    return lambda row: coefficients[0] + sum(c * (value - center) / scale for c, value, center, scale
                                              in zip(coefficients[1:], row['x'], centers, scales))


def _tree_fit(rows, depth=2, min_leaf=8):
    """Árbol CART pequeño, umbrales aprendidos solo de entrenamiento."""
    def node(part, remaining):
        default = mean(row['y'] for row in part)
        if not remaining or len(part) < 2 * min_leaf:
            return lambda row: default
        best = None
        for feature in range(len(part[0]['x'])):
            ordered = sorted(part, key=lambda row: row['x'][feature])
            total, total_sq = sum(r['y'] for r in ordered), sum(r['y'] ** 2 for r in ordered)
            left_sum = left_sq = 0.0
            for index, row in enumerate(ordered[:-1], 1):
                left_sum += row['y']
                left_sq += row['y'] ** 2
                if index < min_leaf or len(ordered) - index < min_leaf or row['x'][feature] == ordered[index]['x'][feature]:
                    continue
                right_sum = total - left_sum
                score = left_sq - left_sum ** 2 / index + total_sq - left_sq - right_sum ** 2 / (len(ordered) - index)
                candidate = (score, feature, (row['x'][feature] + ordered[index]['x'][feature]) / 2)
                if best is None or candidate < best[0]:
                    best = (candidate, ordered[:index], ordered[index:])
        if best is None:
            return lambda row: default
        (_, feature, threshold), left, right = best
        left_model, right_model = node(left, remaining - 1), node(right, remaining - 1)
        return lambda row: left_model(row) if row['x'][feature] <= threshold else right_model(row)
    return node(rows, depth)


def _examples(hourly, horizon):
    examples = []
    for index in range(24, len(hourly) - horizon):
        # Prediction origin is the start of bucket `index`. Only the prior
        # 24 complete buckets can be used; bucket `index` is not available yet.
        window = hourly[index - 24:index]
        target = hourly[index + horizon]
        if any(row[1] is None for row in window) or target[1] is None:
            continue
        if any(row[2] > hourly[index][0] for row in window):
            continue
        if any(b[0] - a[0] != timedelta(hours=1) for a, b in zip(window, window[1:])):
            continue
        if target[0] - hourly[index][0] != timedelta(hours=horizon):
            continue
        values = [row[1] for row in window]
        hour = target[0].hour
        examples.append({'origin': index, 'target': index + horizon, 'y': target[1],
                         'label_available_at': target[2],
                         'last': values[-1], 'average': mean(values),
                         'x': (values[-1], mean(values), values[-1] - values[0],
                               sin(2 * pi * hour / 24), cos(2 * pi * hour / 24))})
    return examples


def _metrics(rows, model):
    errors = [abs(model(row) - row['y']) for row in rows]
    return {'mae': mean(errors), 'rmse': sqrt(mean(error ** 2 for error in errors)), 'n': len(rows)}


def _interval_metrics(calibration, evaluation, model):
    """Calibra bandas conformales en validación y mide cobertura en prueba sellada."""
    residuals = sorted(abs(model(row) - row['y']) for row in calibration)
    result = {}
    for level in (.8, .95):
        # Cuantil conformal de rango ceil((n + 1) * nivel), con saturación finita.
        rank = min(len(residuals), max(1, ceil((len(residuals) + 1) * level)))
        radius = residuals[rank - 1]
        covered = [abs(model(row) - row['y']) <= radius for row in evaluation]
        result[str(int(level * 100))] = {
            'radio': radius,
            'cobertura_observada': mean(covered),
            'ancho_medio': 2 * radius,
            'n_calibracion': len(residuals),
            'n_prueba': len(evaluation),
        }
    return result


def _evaluate_series(hourly, horizon):
    count = len(hourly)
    # Integer arithmetic keeps boundaries identical across runs; float
    # multiplication can make 360 * .7 evaluate just below 252.
    train_end, validation_end = count * 70 // 100, count * 85 // 100
    train_cutoff = hourly[train_end][0]
    validation_cutoff = hourly[validation_end][0]
    examples = _examples(hourly, horizon)
    train = [r for r in examples if r['target'] < train_end and r['label_available_at'] <= train_cutoff]
    validation = [r for r in examples if r['origin'] >= train_end and r['target'] < validation_end
                  and r['label_available_at'] <= validation_cutoff]
    test = [r for r in examples if r['origin'] >= validation_end]
    if min(len(train), len(validation), len(test)) < 8:
        return None
    def candidates(training):
        return {'persistencia': lambda row: row['last'],
                'promedio_24h': lambda row: row['average'],
                'regresion_lineal': _linear_fit(training),
                'arbol_regresion': _tree_fit(training)}
    validation_metrics = {name: _metrics(validation, model) for name, model in candidates(train).items()}
    baseline = min(MODELS[:2], key=lambda name: (validation_metrics[name]['mae'], MODELS.index(name)))
    selected = min(MODELS, key=lambda name: (validation_metrics[name]['mae'], MODELS.index(name)))
    # Reajuste solo con etiquetas anteriores al comienzo del bloque de prueba.
    retrain = train + validation
    test_models = candidates(retrain)
    # Bandas calibradas con la validación, sin usar la prueba para elegir radio.
    validation_models = candidates(train)
    return {'cortes': {'train_fin_exclusivo': hourly[train_end][0].isoformat(),
                       'validation_fin_exclusivo': hourly[validation_end][0].isoformat()},
            'muestras': {'train': len(train), 'validation': len(validation), 'test': len(test)},
            'validacion': validation_metrics, 'prueba': {name: _metrics(test, model) for name, model in test_models.items()},
            'intervalos_prueba': {name: _interval_metrics(validation, test, validation_models[name])
                                  for name in MODELS},
            'baseline': baseline, 'seleccionado': selected,
            'mejora_mae_prueba': _metrics(test, test_models[baseline])['mae'] - _metrics(test, test_models[selected])['mae']}


def evaluate(aggregates, manifest, horizons=HORIZONS):
    """Compara por serie/instalación; nunca mezcla real con simulado ni sensores."""
    groups = defaultdict(dict)
    for row in aggregates:
        if row['granularidad'] != 'hora':
            continue
        key = (str(row['instalacion_id']), row['origen'], str(row['punto_id']),
               str(row['sensor_id']) if row['sensor_id'] is not None else None, row['variable'])
        timestamp = _time(row['inicio_utc'])
        if timestamp in groups[key]:
            raise ValueError('Intervalo duplicado en agregados horarios.')
        value = float(row['valor']) if row['calidad'] == 'completo' and row['cobertura'] == 1 and row['valor'] is not None else None
        available_at = row.get('disponible_en') or row.get('fin_utc') or timestamp + timedelta(hours=1)
        available = _time(available_at)
        groups[key][timestamp] = (value, available)
    results = []
    for key, by_time in sorted(groups.items(), key=lambda item: tuple(str(v) for v in item[0])):
        hourly = [(timestamp, observation[0], observation[1])
                  for timestamp, observation in sorted(by_time.items())]
        for horizon in horizons:
            result = _evaluate_series(hourly, horizon)
            results.append({'instalacion_id': key[0], 'origen': key[1], 'punto_id': key[2],
                            'sensor_id': key[3], 'variable': key[4], 'horizonte_h': horizon,
                            'estado': 'evaluable' if result else 'historial insuficiente', **(result or {})})
    groups_by_installation = defaultdict(list)
    for result in results:
        if result['estado'] == 'evaluable':
            groups_by_installation[(result['instalacion_id'], result['origen'], result['variable'], result['horizonte_h'])].append(result)
    summary = []
    for key, series in sorted(groups_by_installation.items()):
        summary.append({'instalacion_id': key[0], 'origen': key[1], 'variable': key[2], 'horizonte_h': key[3],
                        'series': len(series), 'muestras_prueba': sum(r['muestras']['test'] for r in series),
                        'mae_baseline': sum(r['prueba'][r['baseline']]['mae'] * r['muestras']['test'] for r in series) /
                        sum(r['muestras']['test'] for r in series),
                        'mae_seleccionado': sum(r['prueba'][r['seleccionado']]['mae'] * r['muestras']['test'] for r in series) /
                        sum(r['muestras']['test'] for r in series)})
    source = {'source_hash': manifest['source_hash'], 'version': manifest['version'],
              'source_dataset_id': manifest.get('source_dataset_id'), 'origen': manifest.get('origen')}
    return {'version': VERSION, 'dataset': source, 'variables': ['ultimo', 'media_24h', 'delta_24h',
             'hora_seno', 'hora_coseno'], 'modelos': list(MODELS), 'horizontes_h': list(horizons),
            'alineacion_temporal': {'origen': 'inicio_del_bloque_horario',
                                    'ventana': '24_bloques_completos_previos_disponibles_al_origen',
                                    'objetivo': 'bloque_inicio_origen_mas_horizonte',
                                    'purga_etiquetas': 'disponible_antes_del_corte_de_entrenamiento_o_validacion'},
            'seleccion': 'MAE validación; empate favorece baseline; prueba sellada',
            'intervalos': {'metodo': 'split_conformal_abs_error_v1', 'calibracion': 'validacion temporal',
                           'evaluacion': 'prueba sellada', 'ajuste_predictor': 'solo entrenamiento; sin reajuste con validacion',
                           'niveles': [0.8, 0.95],
                           'advertencia': 'Cobertura empírica temporal; no garantiza cobertura futura bajo deriva o autocorrelación.'},
            'series': results, 'por_instalacion': summary,
            'resultado_id': sha256(dumps([VERSION, source, results], sort_keys=True, default=str).encode()).hexdigest()}
