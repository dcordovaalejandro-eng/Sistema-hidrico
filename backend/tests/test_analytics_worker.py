import json
from threading import Event

from scripts.run_analytics import run_worker


def test_worker_emits_structured_success_and_returns_after_one_pass():
    lines = []
    ticks = iter((10.0, 10.125))
    code = run_worker(None, 0, Event(), run_pass=lambda _: {
        'estado': 'completado', 'procesadas': 2, 'omitidas': 1, 'errores': []},
        emit=lines.append, monotonic=lambda: next(ticks))
    record = json.loads(lines[0])
    assert code == 0
    assert record['evento'] == 'analytics_worker_pass'
    assert record['estado'] == 'completado'
    assert record['procesadas'] == 2 and record['omitidas'] == 1
    assert record['duracion_ms'] == 125 and record['inicio_utc'].endswith('+00:00')


def test_worker_sanitizes_pass_errors_and_reports_nonzero_for_one_shot():
    lines = []
    code = run_worker(None, 0, Event(), run_pass=lambda _: (_ for _ in ()).throw(
        RuntimeError('secret SQL and password')), emit=lines.append)
    record = json.loads(lines[0])
    assert code == 1 and record['estado'] == 'error'
    assert 'secret SQL' not in lines[0] and 'password' not in lines[0]
    assert record['errores'] == []


def test_worker_stops_cleanly_after_signal_during_interval():
    lines = []
    stop = Event()

    def one_pass(_):
        stop.set()
        return {'estado': 'completado', 'procesadas': 0, 'omitidas': 0, 'errores': []}

    code = run_worker(None, 300, stop, run_pass=one_pass, emit=lines.append)
    assert code == 0 and len(lines) == 1
    assert json.loads(lines[0])['estado'] == 'completado'
