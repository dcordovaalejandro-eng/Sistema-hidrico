from datetime import datetime, timezone

import pytest

from app.services.analytics import scheduled


def test_scheduled_worker_requires_actual_schema_version():
    scheduled.validate_schema_version('009')
    with pytest.raises(RuntimeError, match='esquema 009'):
        scheduled.validate_schema_version('008')


def test_empty_installation_does_not_persist(monkeypatch):
    calls = []
    class Repository:
        def __init__(self, connection):
            pass
        def dataset(self, query):
            assert query.origen == 'real'
            return []
        def disconnected_devices(self, query):
            return []
        def save(self, *args):
            calls.append('save')
    monkeypatch.setattr(scheduled, 'AnalyticsRepository', Repository)
    assert scheduled.process_installation(None, {'id': 1, 'zona_horaria': 'America/Lima'},
                                          datetime(2026, 9, 24, tzinfo=timezone.utc)) is False
    assert calls == []


def test_disconnected_installation_persists_real_incident(monkeypatch):
    calls = []
    class Repository:
        def __init__(self, connection):
            pass
        def dataset(self, query):
            return []
        def disconnected_devices(self, query):
            return [{'id': 2}]
        def thresholds(self, query):
            return 'limits'
        def save(self, query, result, rows):
            calls.append(('save', query.origen, rows))
        def save_incidents(self, query, result, devices):
            calls.append(('incidents', devices))
    monkeypatch.setattr(scheduled, 'AnalyticsRepository', Repository)
    monkeypatch.setattr(scheduled, 'analyze', lambda *args: {'alertas': [], 'anomalias': []})
    assert scheduled.process_installation(None, {'id': 1, 'zona_horaria': 'America/Lima'},
                                          datetime(2026, 9, 24, tzinfo=timezone.utc)) is True
    assert calls == [('save', 'real', []), ('incidents', [{'id': 2}])]
