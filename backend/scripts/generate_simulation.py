"""Dataset sintético offline del hito 11. No conecta a API ni base de datos."""
import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

VERSION = '1.0.0'
PROFILES = ('hogar', 'universidad', 'comercio')
SCENARIOS = ('normal', 'pico', 'nocturno', 'fuga_posible', 'fallo_sensor')
UNITS = {'caudal_lmin': 'L/min', 'contador_l': 'L'}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def utc(value):
    return value.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def parse_start(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0):
        raise ValueError('El inicio debe incluir zona UTC (Z o +00:00).')
    if stamp.microsecond:
        raise ValueError('El inicio debe tener precisión de segundos.')
    return stamp.astimezone(timezone.utc)


def normal_flow(profile, local_hour, weekday):
    # Medias del intervalo, no pulsos instantáneos. Escalas ilustrativas.
    if profile == 'hogar':
        return 0.02 if local_hour < 6 else 1.8 if local_hour in (6, 7, 8, 19, 20, 21) else 0.35
    if profile == 'universidad':
        return 5.0 if weekday < 5 and 8 <= local_hour < 19 else 0.05
    return 2.5 if 8 <= local_hour < 21 else 0.03


def build(start='2026-09-21T05:00:00Z', seed=20260924, days=7, step_seconds=900):
    """Devuelve manifiesto, sobres IoT y etiquetas separadas del contrato IoT.

    Cada timestamp es fin de intervalo. El contador acumula el caudal medio
    de ese intervalo; el primer mensaje establece una base de cero.
    """
    anchor = parse_start(start)
    # Seis semanas permiten probar splits temporales más amplios sin afirmar
    # que la historia sintética constituye validación de campo.
    if type(days) is not int or not 1 <= days <= 42:
        raise ValueError('days debe estar entre 1 y 42.')
    if type(step_seconds) is not int or not 60 <= step_seconds <= 3600 or 86400 % step_seconds:
        raise ValueError('step_seconds debe dividir 86400 y estar entre 60 y 3600.')
    if type(seed) is not int:
        raise ValueError('seed debe ser entero.')
    count = days * 86400 // step_seconds
    config = {'start': utc(anchor), 'seed': seed, 'days': days, 'step_seconds': step_seconds}
    dataset_id = hashlib.sha256(encode({'version': VERSION, **config}).encode()).hexdigest()
    messages, labels, devices = [], [], []
    for profile in PROFILES:
        for scenario in SCENARIOS:
            uid = f'SIM-H11-{profile.upper()}-{scenario.upper()}'
            boot = str(uuid5(NAMESPACE_URL, f'hidrico/h11/{dataset_id}/{uid}'))
            # Misma base por perfil para comparar escenarios sin variar el ruido.
            rng = random.Random(f'{VERSION}:{seed}:{profile}')
            total = 0.0
            devices.append({'uid': uid, 'origen': 'simulado', 'instalacion_simulada': uid,
                            'perfil': profile, 'escenario': scenario,
                            'sensores': [{'canal': 'flujo', 'tipo': 'caudal',
                                          'magnitudes': list(UNITS)}]})
            for index in range(count + 1):
                end = anchor + timedelta(seconds=index * step_seconds)
                local = end - timedelta(seconds=step_seconds / 2, hours=5)
                baseline = round(normal_flow(profile, local.hour, local.weekday()) * rng.uniform(0.9, 1.1), 4)
                event = 'normal'
                flow = baseline
                # Incidentes en el último día; el histórico anterior es control.
                last_day = index > count - 86400 // step_seconds
                if index and last_day:
                    if scenario == 'pico' and local.hour == 12:
                        event, flow = scenario, baseline + 10.0
                    elif scenario == 'nocturno' and 1 <= local.hour < 5:
                        event, flow = scenario, baseline + 1.5
                    elif scenario == 'fuga_posible':
                        event, flow = scenario, baseline + 0.8
                    elif scenario == 'fallo_sensor' and 10 <= local.hour < 12:
                        event = scenario
                if index:
                    total += flow * step_seconds / 60
                readings = []
                for magnitude, value in [('caudal_lmin', flow), ('contador_l', round(total, 6))]:
                    failed = event == 'fallo_sensor'
                    readings.append({'canal': 'flujo', 'magnitud': magnitude,
                                     'valor': None if failed else value,
                                     'calidad': 'sin_dato' if failed else 'valida',
                                     'error_codigo': 'SIM_SENSOR_SIN_RESPUESTA' if failed else None,
                                     'contador_epoch': 0 if magnitude == 'contador_l' else None})
                messages.append({'schema_version': 1, 'uid': uid, 'boot_id': boot,
                                 'secuencia': str(index), 'tipo': 'telemetria',
                                 'capturado_en': utc(end), 'reloj_valido': True,
                                 'origen': 'simulado', 'lecturas': readings})
                labels.append({'uid': uid, 'boot_id': boot, 'secuencia': str(index),
                               'origen': 'simulado', 'perfil': profile, 'escenario': scenario,
                               'evento_inyectado': event, 'es_base_contador': index == 0,
                               'inicio_intervalo': utc(end - timedelta(seconds=step_seconds)) if index else None,
                               'fin_intervalo': utc(end),
                               'volumen_simulado_l': round(flow * step_seconds / 60, 6) if index else 0})
    manifest = {'schema_version': 1, 'generator_version': VERSION, 'dataset_id': dataset_id,
                'origen': 'simulado', 'config': config, 'zona_horaria_perfil': 'America/Lima (UTC-05:00)',
                'message_count': len(messages), 'reading_count': 2 * len(messages),
                'label_count': len(labels), 'devices': devices, 'unidades': UNITS,
                'aviso': 'Datos sintéticos; no son mediciones reales ni evidencia de exactitud en campo.',
                'supuestos': [
                    'Perfiles y ruido uniforme ±10% ilustrativos, sin ajuste a población real.',
                    'Un punto independiente por equipo; contador en litros integra caudal medio del intervalo.',
                    'Incidentes en el último día; horas interpretadas en UTC-05:00.',
                    'Posible fuga es un incremento sintético persistente, no diagnóstico confirmado.',
                    'Fallo de lectura conserva totalizador interno; al recuperarse incluye volumen del hueco.',
                    'Sin reinicios, pérdidas de red, deriva de reloj ni modelo hidráulico de presión/nivel.',
                    'Etiquetas contienen verdad sintética de referencia; excluirlas de variables predictoras.']}
    return manifest, messages, labels


def export(output, **config):
    manifest, messages, labels = build(**config)
    payloads = {
        'mensajes.jsonl': ''.join(encode(row) + '\n' for row in messages).encode('utf-8'),
        'etiquetas.jsonl': ''.join(encode(row) + '\n' for row in labels).encode('utf-8'),
    }
    manifest['files'] = {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                         for name, data in payloads.items()}
    # Directorio nuevo: evita reemplazar accidentalmente una colección existente.
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    for name, data in payloads.items():
        (output / name).write_bytes(data)
    (output / 'manifest.json').write_bytes((encode(manifest) + '\n').encode('utf-8'))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Directorio nuevo exclusivo de simulación')
    parser.add_argument('--start', default='2026-09-21T05:00:00Z')
    parser.add_argument('--seed', type=int, default=20260924)
    parser.add_argument('--days', type=int, default=7)
    parser.add_argument('--step-seconds', type=int, default=900)
    args = parser.parse_args()
    try:
        manifest = export(args.output, start=args.start, seed=args.seed,
                          days=args.days, step_seconds=args.step_seconds)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'No se generó el dataset: {exc}\n')
    print(f"Dataset simulado {manifest['dataset_id']}: {manifest['message_count']} mensajes en {args.output}")


if __name__ == '__main__':
    main()
