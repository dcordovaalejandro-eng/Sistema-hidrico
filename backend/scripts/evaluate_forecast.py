"""Compara modelos de forecasting con un dataset procesado del hito 12."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.analytics.forecast_evaluation import evaluate


def run(source, output):
    source, output = Path(source), Path(output)
    manifest = json.loads((source / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('version') != 'pipeline-1.0.0':
        raise ValueError('Versión del dataset procesado no admitida.')
    source_file = source / 'agregados.jsonl'
    if source_file.stat().st_size > 100 * 1024 * 1024:
        raise ValueError('El archivo de agregados supera 100 MiB.')
    payload = source_file.read_bytes()
    if hashlib.sha256(payload).hexdigest() != manifest['files']['agregados.jsonl']['sha256']:
        raise ValueError('El hash de agregados no coincide con el manifiesto.')
    rows = [json.loads(line) for line in payload.splitlines() if line.strip()]
    result = evaluate(rows, manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write('\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Directorio de build_analytics_dataset.py')
    parser.add_argument('--output', type=Path, required=True, help='Archivo JSON nuevo; no se sobrescribe')
    args = parser.parse_args()
    try:
        result = run(args.source, args.output)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'No se completó la evaluación: {exc}\n')
    print(json.dumps({'resultado_id': result['resultado_id'], 'series': len(result['series']),
                      'por_instalacion': result['por_instalacion']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
