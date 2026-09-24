"""Programador externo: python scripts/run_analytics.py --interval-seconds 300."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings
from app.repositories.database import create_database_engine
from app.services.analytics.scheduled import run_once


def main():
    parser = argparse.ArgumentParser(description='Analítica periódica de instalaciones reales')
    parser.add_argument('--interval-seconds', type=int, default=0,
                        help='0: una pasada; >=60: repetir hasta detener el proceso')
    args = parser.parse_args()
    if args.interval_seconds and args.interval_seconds < 60:
        parser.error('El intervalo debe ser 0 o al menos 60 segundos.')
    settings = Settings()
    engine = create_database_engine(settings)
    try:
        while True:
            try:
                outcome = run_once(engine)
            except Exception:
                print(json.dumps({'estado': 'error', 'mensaje': 'Fallo de conexión o esquema; revisar entorno.'}), flush=True)
                if not args.interval_seconds:
                    return 1
            else:
                print(json.dumps(outcome, ensure_ascii=False), flush=True)
                if not args.interval_seconds and outcome['estado'] == 'parcial':
                    return 1
            if not args.interval_seconds:
                return 0
            time.sleep(args.interval_seconds)
    finally:
        engine.dispose()


if __name__ == '__main__':
    raise SystemExit(main())
