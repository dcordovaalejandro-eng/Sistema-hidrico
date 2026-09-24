from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.core.errors import ServiceError
from app.repositories.analytics import AnalyticsRepository
from app.services.analytics.incidents import incident_specs


def test_incident_priority_dedup_and_communication_evidence():
    end = datetime(2026, 9, 24, 12, tzinfo=timezone.utc)
    observed = {'tipo': 'consumo_alto', 'punto_id': '7', 'sensor_id': None,
                'mensaje': 'Consumo alto observado.', 'inicio': end.isoformat()}
    risk = {'tipo_alerta': 'consumo_alto', 'punto_id': '7', 'sensor_id': None,
            'severidad': 'critical', 'mensaje': 'Riesgo proyectado.'}
    level = {'tipo_alerta': 'nivel_bajo', 'punto_id': '8', 'sensor_id': '3',
             'severidad': 'critical', 'mensaje': 'Nivel bajo proyectado.'}
    result = {'instalacion_id': '2', 'origen': 'real', 'anomalias': [observed], 'alertas': [risk, level]}
    devices = [{'id': 5, 'uid': 'ESP-5', 'ultima_comunicacion': end - timedelta(minutes=10),
                'desconexion_s': 180}]
    items = incident_specs(result, devices, end)
    assert {item['tipo'] for item in items} == {'consumo_inusual', 'nivel_bajo', 'comunicacion_perdida'}
    assert next(item for item in items if item['tipo'] == 'consumo_inusual')['evidencia']['fuente'] == 'anomalia_observada'
    assert next(item for item in items if item['tipo'] == 'nivel_bajo')['nivel'] == 'critica'
    assert next(item for item in items if item['tipo'] == 'comunicacion_perdida')['evidencia']['retraso_s'] == 600
    assert [item['dedup_key'] for item in items] == [item['dedup_key'] for item in incident_specs(result, devices, end)]
    assert [item['dedup_key'] for item in items] != [item['dedup_key'] for item in incident_specs(result, devices, end + timedelta(days=1))]


def test_no_signal_creates_no_incident_and_possible_leak_is_not_confirmed():
    end = datetime(2026, 9, 24, tzinfo=timezone.utc)
    result = {'instalacion_id': '1', 'origen': 'simulado', 'anomalias': [], 'alertas': []}
    assert incident_specs(result, [], end) == []
    result['anomalias'].append({'tipo': 'flujo_continuo', 'punto_id': '1', 'sensor_id': '2',
                                'mensaje': 'Flujo compatible con posible fuga; requiere inspección.'})
    item, = incident_specs(result, [], end)
    assert item['tipo'] == 'fuga_posible' and item['nivel'] == 'preventiva'
    assert 'posible fuga' in item['mensaje']


def test_attention_transitions_are_idempotent_and_closed_incidents_stay_closed(monkeypatch):
    import app.repositories.analytics as repository
    state = {'value': 'abierta'}
    def lookup(connection, sql, **params):
        return {'id': 4, 'estado': state['value']}
    def execute(connection, sql, **params):
        state['value'] = params['state']
    monkeypatch.setattr(repository, 'one', lookup)
    monkeypatch.setattr(repository, 'run', execute)
    repo = AnalyticsRepository(None)
    q = SimpleNamespace(instalacion_id=1, origen='real')
    assert repo.update_incident(q, 4, 'reconocida')
    assert not repo.update_incident(q, 4, 'reconocida')
    assert repo.update_incident(q, 4, 'resuelta')
    with pytest.raises(ServiceError) as exc:
        repo.update_incident(q, 4, 'descartada')
    assert exc.value.status == 409
