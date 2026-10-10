"""Programador externo: python scripts/run_analytics.py --interval-seconds 300."""
import argparse
import json
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Event

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings
from app.repositories.database import create_database_engine
from app.services.analytics.scheduled import run_once


def run_worker(engine, interval_seconds, stop_event, run_pass=run_once, emit=print,
               monotonic=time.monotonic):
    """Run analytics until stopped; emit one secret-free JSON record per pass."""
    while not stop_event.is_set():
        started_at = datetime.now(timezone.utc)
        started = monotonic()
        try:
            outcome = run_pass(engine)
        except Exception:
            record = {'evento': 'analytics_worker_pass', 'estado': 'error',
                      'mensaje': 'Fallo de conexión o esquema; revisar entorno.',
                      'procesadas': 0, 'omitidas': 0, 'errores': []}
        else:
            record = {'evento': 'analytics_worker_pass', **outcome}
        record.update(inicio_utc=started_at.isoformat(),
                      duracion_ms=max(0, round((monotonic() - started) * 1000)))
        emit(json.dumps(record, ensure_ascii=False, separators=(',', ':')))

        if not interval_seconds:
            return 1 if record['estado'] in ('error', 'parcial') else 0
        if stop_event.wait(interval_seconds):
            break
    return 0


def main():
    parser = argparse.ArgumentParser(description='Analítica periódica de instalaciones reales')
    parser.add_argument('--interval-seconds', type=int, default=0,
                        help='0: una pasada; >=60: repetir hasta detener el proceso')
    args = parser.parse_args()
    if args.interval_seconds and args.interval_seconds < 60:
        parser.error('El intervalo debe ser 0 o al menos 60 segundos.')
    settings = Settings()
    engine = create_database_engine(settings)
    stop_event = Event()

    def request_stop(_signum, _frame):
        stop_event.set()

    signal.signal(signal.SIGINT, request_stop)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, request_stop)
    try:
        return run_worker(engine, args.interval_seconds, stop_event)
    finally:
        engine.dispose()


if __name__ == '__main__':
    raise SystemExit(main())
