"""Transforma un dataset del hito 11 en artefactos reproducibles del hito 12."""
import argparse
import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))

from app.services.analytics.processing import build_pipeline, encode, stamp


def load_simulation(directory):
    directory = Path(directory)
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('generator_version') != '1.0.0' or manifest.get('origen') != 'simulado':
        raise ValueError('Solo se admite el formato simulado versionado del hito 11.')
    if (directory / 'mensajes.jsonl').stat().st_size > 100 * 1024 * 1024:
        raise ValueError('Máximo 100 MiB de mensajes por lote; dividir la entrada.')
    data = (directory / 'mensajes.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest['files']['mensajes.jsonl']['sha256']:
        raise ValueError('El hash de mensajes no coincide con el manifiesto.')
    devices = {d['uid'] for d in manifest['devices'] if d['origen'] == 'simulado'}
    step = manifest['config']['step_seconds']
    rows = []
    for line in data.decode('utf-8').splitlines():
        message = json.loads(line)
        if message['origen'] != 'simulado' or message['uid'] not in devices or not message['uid'].startswith('SIM-H11-'):
            raise ValueError('Origen o dispositivo no admitido en el dataset simulado.')
        for reading in message['lecturas']:
            counter = reading['magnitud'] == 'contador_l'
            # El generador H11 define caudal como media del intervalo que termina
            # en capturado_en. Moverlo al inicio es específico de ese contrato,
            # nunca una reinterpretación automática de telemetría real.
            if not counter and message['secuencia'] == '0':
                continue
            t = stamp(message['capturado_en']) if message['reloj_valido'] else None
            if t and not counter:
                t -= timedelta(seconds=step)
            rows.append({'instalacion_id': message['uid'], 'punto_id': message['uid'] + ':punto',
                         'sensor_id': message['uid'] + ':' + reading['canal'], 'origen': 'simulado',
                         'variable': reading['magnitud'], 'timestamp': t, 'valor': reading['valor'],
                         'calidad': reading['calidad'], 'contador_epoch': reading['contador_epoch']})
    return manifest, rows


def export(source, output, granularities=None):
    source_manifest, rows = load_simulation(source)
    config = source_manifest['config']
    start = stamp(config['start'])
    result = build_pipeline(rows, start=start, end=start + timedelta(days=config['days']),
                            cadence_seconds=config['step_seconds'], granularities=granularities)
    result['manifest']['source_dataset_id'] = source_manifest['dataset_id']
    result['manifest']['source_file_sha256'] = source_manifest['files']['mensajes.jsonl']['sha256']
    result['manifest']['origen'] = 'simulado'
    payloads = {name + '.jsonl': ''.join(encode(row) + '\n' for row in result[name]).encode('utf-8')
                for name in ('agregados', 'forecasting', 'anomalias', 'rechazos')}
    result['manifest']['files'] = {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                                   for name, data in payloads.items()}
    target = Path(output)
    target.mkdir(parents=True, exist_ok=False)
    for name, data in payloads.items():
        (target / name).write_bytes(data)
    (target / 'manifest.json').write_bytes((encode(result['manifest']) + '\n').encode('utf-8'))
    return result['manifest']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='Directorio nuevo')
    parser.add_argument('--granularidad', choices=('minuto', 'hora', 'dia'), action='append',
                        help='Repetible; por defecto minuto, hora y dia. Pronostico requiere hora.')
    args = parser.parse_args()
    try:
        manifest = export(args.source, args.output, args.granularidad)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'No se completó el procesamiento: {exc}\n')
    print(encode(manifest))


if __name__ == '__main__':
    main()
