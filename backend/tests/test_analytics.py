from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.analytics import analytics_service
from app.api.auth import current_user
from app.main import create_app
from app.models.analytics import AnalyticsQuery, Thresholds
from app.services.analytics.engine import analyze, classify, forecast, hourly, pattern
from app.services.analytics.features import consumption_from_counters
from app.services.analytics.pipeline import build_analytic_dataset
from test_base import Repository, settings

START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def dataset(variable='consumo_l', count=144, function=lambda i: 100):
    return [dict(timestamp=START + timedelta(hours=i), punto_id='1', sensor_id=None if variable=='consumo_l' else '1',
                 variable=variable, valor=function(i), calidad='valida', origen='real', instalacion_id='1', contador_epoch=1)
            for i in range(count)]


def test_expected_consumption_no_target_leakage():
    rows = dataset(function=lambda i: 100 if i < 143 else 500)
    result = analyze(rows, START + timedelta(hours=144))
    p = result['patrones'][0]
    assert p['consumo_esperado'] == 100 and p['consumo_real'] == 500
    assert p['categoria'] == 'critico'
    assert not result['alertas']  # Un pico aislado no dispara aviso persistente.
    assert p['promedio_diario_l'] == 2400


def test_sustained_anomaly_and_nocturnal_leak():
    # UTC 05:00 => medianoche Lima.
    rows = dataset(count=150, function=lambda i: 400 if i >= 147 else 100)
    result = analyze(rows, START + timedelta(hours=150))
    types = {a['tipo_alerta'] for a in result['alertas']}
    assert {'consumo_alto', 'fuga_posible'} <= types
    assert all(0 <= a['probabilidad'] <= 1 for a in result['alertas'])


def test_build_analytic_dataset_normalizes_and_aggregates_series():
    rows = [
        dict(timestamp=START + timedelta(hours=1), punto_id='1', sensor_id='s1', variable='nivel_cm', valor=100,
             calidad='valida', origen='real', instalacion_id='1', contador_epoch=1),
        dict(timestamp=START + timedelta(hours=1) + timedelta(minutes=30), punto_id='1', sensor_id='s1',
             variable='nivel_cm', valor=110, calidad='valida', origen='real', instalacion_id='1', contador_epoch=1),
        dict(timestamp=START + timedelta(hours=2), punto_id='1', sensor_id='s1', variable='nivel_cm', valor=None,
             calidad='invalida', origen='real', instalacion_id='1', contador_epoch=1),
        dict(timestamp=START + timedelta(hours=3), punto_id='1', sensor_id='s1', variable='nivel_cm', valor=120,
             calidad='valida', origen='real', instalacion_id='1', contador_epoch=1),
    ]
    dataset_out = build_analytic_dataset(rows)
    assert dataset_out['summary']['valid_rows'] == 3
    assert dataset_out['summary']['invalid_rows'] == 1
    assert dataset_out['series'][('1', 's1', 'nivel_cm')]['hourly'][0][1] == pytest.approx(105)
    assert dataset_out['series'][('1', 's1', 'nivel_cm')]['daily'][0][1] == pytest.approx(110)
    assert dataset_out['summary']['coverage'] >= 0.75


@pytest.mark.parametrize('horizon', [6, 12, 24])
def test_low_level_forecast_and_evaluation(horizon):
    rows = dataset('nivel_cm', function=lambda i: 220-i)
    result = analyze(rows, START + timedelta(hours=144), horizon, thresholds=Thresholds(nivel_min_cm=80))
    p = result['predicciones'][0]
    assert p['estimado'] == pytest.approx(77-horizon)
    assert p['limite_inferior'] <= p['estimado'] <= p['limite_superior']
    assert p['metricas']['mae'] < p['metricas']['mae_baseline']
    assert result['alertas'][0]['tipo_alerta'] == 'nivel_bajo'


@pytest.mark.parametrize('case', ['empty','short','stale','gap','invalid'])
def test_insufficient_history(case):
    rows = dataset(count=144)
    if case == 'empty': rows=[]
    if case == 'short': rows=rows[-20:]
    if case == 'stale': rows=rows[:-10]
    if case == 'gap': rows.pop(-20)
    if case == 'invalid':
        for row in rows: row['calidad']='invalida'
    result = analyze(rows, START + timedelta(hours=144))
    assert result['estado'] == 'historial insuficiente'
    assert result['predicciones'] == result['alertas'] == []


def test_sensor_and_point_isolation():
    a = dataset('presion_kpa', function=lambda i: 100)
    b = [dict(r,sensor_id='2',valor=300) for r in a]
    r = analyze(a+b, START + timedelta(hours=144))
    assert {p['estimado'] for p in r['predicciones']} == {100,300}


def test_thresholds_not_invented_and_ph_bounds():
    result = analyze(dataset('nivel_cm',function=lambda i: 10), START + timedelta(hours=144))
    assert result['alertas'] == []
    with pytest.raises(ValidationError): Thresholds(ph_min=9,ph_max=7)
    with pytest.raises(ValidationError): Thresholds(nivel_min_cm=float('nan'))


def test_counter_reset_gap_and_redundant_sensors():
    rows = dataset('contador_l',count=5,function=lambda i: i*100)
    for r in rows: r['sensor_id']='1'
    assert [r['valor'] for r in consumption_from_counters(rows,START+timedelta(hours=5))] == [100]*4
    rows[2]['contador_epoch']=2
    assert len(consumption_from_counters(rows,START+timedelta(hours=5))) == 2
    assert consumption_from_counters(rows+[dict(r,sensor_id='2') for r in rows],START+timedelta(hours=5)) == []


def test_query_validation():
    with pytest.raises(ValidationError): AnalyticsQuery(instalacion_id=1,desde=START,hasta=START)
    with pytest.raises(ValidationError): AnalyticsQuery(instalacion_id=1,horizonte=8)
    with pytest.raises(ValidationError): AnalyticsQuery(instalacion_id=1,desde='2026-01-01T00:00:00')


@pytest.mark.parametrize('variable,value,thresholds,kind', [
    ('presion_kpa',10,Thresholds(presion_min_kpa=50),'presion_baja'),
    ('ph',9,Thresholds(ph_max=8),'calidad_agua'),
    ('turbidez_ntu',20,Thresholds(turbidez_max_ntu=10),'calidad_agua'),
])
def test_operational_risk_rules(variable,value,thresholds,kind):
    result=analyze(dataset(variable,function=lambda i:value),START+timedelta(hours=144),thresholds=thresholds)
    assert result['alertas'][0]['tipo_alerta']==kind


def test_degraded_sensor_and_zero_consumption():
    rows=dataset('presion_kpa')
    # Varias lecturas inválidas en la última hora, junto a una lectura válida.
    rows += [dict(rows[-1],timestamp=rows[-1]['timestamp']+timedelta(minutes=i),calidad='invalida',valor=None) for i in (10,20,30)]
    result=analyze(rows,START+timedelta(hours=144))
    assert any(a['tipo_alerta']=='sensor_anomalo' for a in result['alertas'])
    result=analyze(dataset(function=lambda i:0),START+timedelta(hours=144))
    assert result['predicciones'][0]['metricas']['error_relativo'] is None
    assert result['alertas']==[]


def test_analytics_openapi_contract():
    import json
    from pathlib import Path
    from openapi_spec_validator import validate
    schema=json.loads((Path(__file__).parents[2]/'contracts/analytics.openapi.json').read_text(encoding='utf-8'))
    validate(schema)
    runtime=create_app().openapi()
    assert schema['paths']=={k:v for k,v in runtime['paths'].items() if k.startswith('/api/v1/analytics')}


class FakeAnalytics:
    def calculate(self,user,q,persist=False):
        return dict(analyze(dataset('nivel_cm'), START+timedelta(hours=144),q.horizonte),instalacion_id=str(q.instalacion_id),origen=q.origen)
    def alerts(self,user,q,alert_id=None):
        return {'datos': [], 'limite': q.limite, 'offset': q.offset}


@pytest.fixture
def client():
    app=create_app(settings(),Repository())
    app.dependency_overrides[current_user]=lambda: {'id':1}
    app.dependency_overrides[analytics_service]=lambda: FakeAnalytics()
    with TestClient(app) as client: yield client


def test_prediction_endpoint(client):
    response=client.get('/api/v1/analytics/predictions?instalacion_id=1&horizonte=6')
    assert response.status_code==200,response.text
    assert response.json()['datos'][0]['horizonte']==6


def test_alerts_endpoint_and_bad_filters(client):
    assert client.get('/api/v1/analytics/alerts?instalacion_id=1').json()['datos']==[]
    for params in ['instalacion_id=0','instalacion_id=1&severidad=unknown','instalacion_id=1&variable=unknown','instalacion_id=1&horizonte=8']:
        assert client.get('/api/v1/analytics/alerts?'+params).status_code==422


def test_authentication_required():
    with TestClient(create_app(settings(),Repository())) as c:
        assert c.get('/api/v1/analytics/predictions?instalacion_id=1').status_code==503
