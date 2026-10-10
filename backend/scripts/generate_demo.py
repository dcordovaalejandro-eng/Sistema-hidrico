"""Genera un escenario sintético reproducible para la web estática.

No usar estas mediciones para entrenar ni evaluar modelos de producción.
"""
import argparse
import json
import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))

from app.models.analytics import Thresholds  # noqa: E402
from app.services.analytics.engine import analyze  # noqa: E402


def build(as_of: datetime, seed: int = 20260925):
    rng = random.Random(seed)
    end = as_of.replace(minute=0, second=0, microsecond=0)
    rows = []
    for i in range(240):
        stamp = end - timedelta(hours=240-i)
        local_hour = (stamp - timedelta(hours=5)).hour
        daily = math.sin(2 * math.pi * (local_hour - 7) / 24)
        incident = i >= 237
        values = {
            'consumo_l': max(1, 42 + 13 * daily + (31 if incident else 0) + rng.gauss(0, 1.3)),
            'nivel_cm': max(0, 84 - (max(0, i-216) * 1.05) + rng.gauss(0, .35)),
            'presion_kpa': max(0, 283 - (max(0, i-216) * 2.15) + rng.gauss(0, 1.1)),
            'caudal_lmin': max(0, 17 + 2 * daily + rng.gauss(0, .3)),
            'ph': min(14, max(0, 7.1 + rng.gauss(0, .04))),
            'turbidez_ntu': max(0, 1.1 + rng.gauss(0, .07)),
        }
        for variable, value in values.items():
            rows.append({
                'timestamp': stamp, 'instalacion_id': 'demo-1', 'punto_id': '101',
                'sensor_id': None if variable == 'consumo_l' else {
                    'nivel_cm': '201', 'presion_kpa': '202', 'caudal_lmin': '203',
                    'ph': '204', 'turbidez_ntu': '205'}[variable],
                'variable': variable, 'valor': round(value, 3),
                'origen': 'simulado', 'calidad': 'valida',
            })
    thresholds = Thresholds(nivel_min_cm=62, presion_min_kpa=240,
                            ph_min=6.5, ph_max=8.5, turbidez_max_ntu=5)
    runs = {}
    for horizon in (6, 12, 24):
        result = analyze(rows, end, horizon=horizon, thresholds=thresholds)
        result.update(instalacion_id='demo-1', origen='simulado')
        for index, alert in enumerate(result['alertas'], 1):
            alert['id'] = f'demo-{horizon}-{index}'
        runs[str(horizon)] = result
    summary = {
        'schema_version': 1, 'seed': seed, 'as_of': end.isoformat(),
        'notice': 'Datos sintéticos de prueba. No son lecturas reales ni métricas de producción.',
        'scenario': 'Demanda elevada persistente y descenso de nivel/presión al final del historial.',
        'measurement_count': len(rows), 'runs': runs,
    }
    return summary, rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', default='2026-09-23T18:00:00+00:00',
                        help='Fin UTC del historial, ISO 8601; reproducible por defecto')
    parser.add_argument('--seed', type=int, default=20260925)
    args = parser.parse_args()
    anchor = datetime.fromisoformat(args.as_of)
    if anchor.tzinfo is None:
        parser.error('--as-of requiere zona horaria')
    data, rows = build(anchor.astimezone(timezone.utc), args.seed)
    measurements = ROOT / 'backend' / 'fixtures' / 'demo_measurements.json'
    measurements.parent.mkdir(parents=True, exist_ok=True)
    measurements.write_text(json.dumps({
        'schema_version': 1, 'seed': args.seed, 'as_of': data['as_of'],
        'origen': 'simulado', 'calidad_descripcion': 'Lecturas sintéticas válidas para pruebas funcionales.',
        'measurements': [{**row, 'timestamp': row['timestamp'].isoformat()} for row in rows],
    }, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    web_fixture = ROOT / 'web' / 'data' / 'demo.json'
    web_fixture.parent.mkdir(parents=True, exist_ok=True)
    web_fixture.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'{measurements} y {web_fixture}: {data["measurement_count"]} mediciones sintéticas; '
          + ', '.join(f'{h}h={len(r["predicciones"])} pronósticos/{len(r["alertas"])} alertas'
                      for h, r in data['runs'].items()))
