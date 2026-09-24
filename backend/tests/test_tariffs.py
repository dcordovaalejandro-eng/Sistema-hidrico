from datetime import date
from decimal import Decimal
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.tariffs import ContractQuoteRequest
from app.core.errors import ServiceError
from app.main import create_app
from app.services.tariff_quote import TariffQuoteService, select_plan
from app.services.tariffs import TariffPlan, TariffTramo, estimate_cost, estimate_cost_from_forecast
from test_base import Repository, settings


def test_tariff_engine_applies_fixed_charge_and_tranches():
    tarifa = TariffPlan(
        empresa_id='empresa-demo',
        categoria='residencial',
        vigente_desde=date(2026, 1, 1),
        cargo_fijo=1500.0,
        fuente_url='https://ejemplo.test/tarifa-demo',
        tramos=[
            TariffTramo(desde_m3=0, hasta_m3=10, precio_m3=1200.0, concepto='bajo'),
            TariffTramo(desde_m3=10, hasta_m3=20, precio_m3=1800.0, concepto='medio'),
            TariffTramo(desde_m3=20, hasta_m3=None, precio_m3=2200.0, concepto='alto'),
        ],
    )

    resultado = estimate_cost(30000, tarifa)

    assert resultado['volumen_m3'] == 30.0
    assert resultado['cargo_fijo'] == 1500.0
    assert resultado['total'] == 1500.0 + 10 * 1200.0 + 10 * 1800.0 + 10 * 2200.0
    assert resultado['desglose'][0]['concepto'] == 'bajo'
    assert resultado['desglose'][1]['concepto'] == 'medio'
    assert resultado['desglose'][2]['concepto'] == 'alto'
    assert resultado['fuente'] == 'https://ejemplo.test/tarifa-demo'


def test_tariff_engine_uses_forecasted_volume_in_estimate():
    tarifa = TariffPlan(
        empresa_id='empresa-demo',
        categoria='residencial',
        vigente_desde=date(2026, 1, 1),
        cargo_fijo=500.0,
        fuente_url='https://ejemplo.test/tarifa-demo',
        tramos=[
            TariffTramo(desde_m3=0, hasta_m3=5, precio_m3=1000.0, concepto='base'),
            TariffTramo(desde_m3=5, hasta_m3=None, precio_m3=1500.0, concepto='siguiente'),
        ],
    )

    resultado = estimate_cost_from_forecast(8000, tarifa, source='ejecucion-test')

    assert resultado['volumen_m3'] == 8.0
    assert resultado['cargo_fijo'] == 500.0
    assert resultado['total'] == 500.0 + 5 * 1000.0 + 3 * 1500.0
    assert resultado['fuente'] == 'https://ejemplo.test/tarifa-demo'
    assert resultado['fuente_prediccion'] == 'ejecucion-test'


def test_tariff_engine_handles_partial_volume_without_crossing_tranche_limits():
    tarifa = TariffPlan(
        empresa_id='empresa-demo',
        categoria='comercial',
        vigente_desde=date(2026, 1, 1),
        cargo_fijo=0.0,
        fuente_url='https://ejemplo.test/tarifa-demo',
        tramos=[
            TariffTramo(desde_m3=0, hasta_m3=5, precio_m3=1000.0, concepto='base'),
            TariffTramo(desde_m3=5, hasta_m3=15, precio_m3=1500.0, concepto='intermedio'),
        ],
    )

    resultado = estimate_cost(8000, tarifa)

    assert resultado['volumen_m3'] == 8.0
    assert resultado['total'] == 5 * 1000.0 + 3 * 1500.0
    assert resultado['desglose'][0]['cantidad_m3'] == 5.0
    assert resultado['desglose'][1]['cantidad_m3'] == 3.0


def test_manual_case_rounding_extras_and_tax():
    plan = TariffPlan(empresa_id='1', categoria='domestica', vigente_desde=date(2026, 1, 1),
                      vigente_hasta=date(2027, 1, 1), fuente_url='https://ejemplo.test/ficticia',
                      cargo_fijo=Decimal('3.125'), reglas={'schema_version': 1,
                      'conceptos_fijos': [{'concepto': 'Saneamiento', 'importe': '2.005'}],
                      'impuesto_porcentaje': '10'},
                      tramos=[TariffTramo(desde_m3=0, hasta_m3=10, precio_m3='1.005', concepto='primer tramo'),
                              TariffTramo(desde_m3=10, precio_m3='2.005', concepto='segundo tramo')])
    result = estimate_cost(15000, plan, date(2026, 6, 1))
    assert result['volumen_m3'] == 15
    assert [item['importe'] for item in result['desglose']] == [10.05, 10.03]
    assert result['cargo_fijo'] == 3.13
    assert result['conceptos_fijos'][0]['importe'] == 2.01
    assert result['impuesto'] == 2.52
    assert result['total'] == 27.74
    assert result['moneda'] == 'PEN' and 'no es un recibo oficial' in result['aviso']


def test_reject_gaps_uncovered_volume_invalid_date_and_nonfinite():
    base = dict(empresa_id='1', categoria='domestica', vigente_desde=date(2026, 1, 1),
                vigente_hasta=date(2026, 7, 1), fuente_url='https://ejemplo.test/ficticia')
    with pytest.raises(ValidationError, match='contiguos'):
        TariffPlan(**base, tramos=[TariffTramo(desde_m3=0, hasta_m3=5, precio_m3=1, concepto='a'),
                                   TariffTramo(desde_m3=6, precio_m3=2, concepto='b')])
    finite = TariffPlan(**base, tramos=[TariffTramo(desde_m3=0, hasta_m3=5, precio_m3=1, concepto='a')])
    with pytest.raises(ValueError, match='no cubre'):
        estimate_cost(6000, finite)
    with pytest.raises(ValueError, match='vigente'):
        estimate_cost(1000, finite, date(2026, 7, 1))
    with pytest.raises(ValueError, match='finito'):
        estimate_cost(float('nan'), finite)


def test_catalog_selects_only_unambiguous_full_cycle_and_known_rules():
    contract = {'inicio_ciclo': date(2026, 1, 1), 'fin_ciclo': date(2026, 2, 1)}
    version = {'id': 3, 'empresa_id': 1, 'categoria': 'domestica',
               'vigente_desde': date(2025, 1, 1), 'vigente_hasta': None,
               'moneda': 'PEN', 'cargo_fijo': Decimal('2'), 'fuente_url': 'https://ejemplo.test/ficticia',
               'reglas_json': {'schema_version': 1, 'conceptos_fijos': [], 'impuesto_porcentaje': 0}}
    tranches = [{'desde_m3': Decimal('0'), 'hasta_m3': None, 'precio_m3': Decimal('1.5')}]
    assert select_plan(contract, [version], tranches).tarifa_id == '3'
    with pytest.raises(ServiceError) as exc:
        select_plan(contract, [], tranches)
    assert exc.value.code == 'TARIFA_AUSENTE'
    with pytest.raises(ServiceError) as exc:
        select_plan(contract, [version, version], tranches)
    assert exc.value.code == 'TARIFA_AMBIGUA'
    with pytest.raises(ServiceError) as exc:
        select_plan(contract, [{**version, 'vigente_hasta': date(2026, 1, 15)}], tranches)
    assert exc.value.code == 'VIGENCIA_INCOMPLETA'
    with pytest.raises(ServiceError) as exc:
        select_plan(contract, [{**version, 'reglas_json': {'schema_version': 1, 'cargo_no_soportado': 1}}], tranches)
    assert exc.value.code == 'TARIFA_INCOMPATIBLE'


def test_contract_quote_requires_explicit_origin_source_and_authentication():
    with pytest.raises(ValidationError, match='fuente'):
        ContractQuoteRequest(contrato_id=1, origen='real', volumen_medido_l='1000',
                             volumen_pronosticado_l='500')
    with pytest.raises(ValidationError):
        ContractQuoteRequest(contrato_id=1, origen='inventado', volumen_medido_l='1000')
    with TestClient(create_app(settings(), Repository())) as client:
        response = client.post('/api/v1/tarifas/contratos/estimacion', json={
            'contrato_id': 1, 'origen': 'real', 'volumen_medido_l': '1000'})
    assert response.status_code in (401, 503)


def test_authorized_quote_keeps_volume_sources_and_persists_snapshot(monkeypatch):
    import app.services.tariff_quote as module
    contract = {'id': 7, 'instalacion_id': 3, 'empresa_id': 2, 'categoria': 'domestica',
                'inicio_ciclo': date(2026, 1, 1), 'fin_ciclo': date(2026, 2, 1), 'organizacion_id': 5}
    version = {'id': 9, 'empresa_id': 2, 'categoria': 'domestica', 'vigente_desde': date(2025, 1, 1),
               'vigente_hasta': None, 'moneda': 'PEN', 'cargo_fijo': Decimal('2'),
               'fuente_url': 'https://ejemplo.test/ficticia', 'reglas_json': {
                   'schema_version': 1, 'conceptos_fijos': [], 'impuesto_porcentaje': 0}}
    saved = []
    class FakeRepo:
        def __init__(self, connection): pass
        def contract(self, contract_id): return contract if contract_id == 7 else None
        def overlapping_tariffs(self, selected): return [version]
        def tranches(self, tariff_id): return [{'desde_m3': Decimal('0'), 'hasta_m3': None,
                                               'precio_m3': Decimal('1.5')}]
        def save(self, selected, origin, quote):
            saved.append((selected, origin, quote.copy()))
            return 11
    class FakeDatabase:
        @contextmanager
        def transaction(self): yield object()
    auth = SimpleNamespace(repository=FakeDatabase(), _locked_user=lambda connection, user: None)
    monkeypatch.setattr(module, 'TariffRepository', FakeRepo)
    monkeypatch.setattr(TariffQuoteService, 'member', lambda self, connection, user, org, roles: roles)
    monkeypatch.setattr(module, 'audit', lambda *args: None)
    payload = ContractQuoteRequest(contrato_id=7, origen='simulado', volumen_medido_l='12000',
                                   volumen_pronosticado_l='3000', fuente_pronostico='escenario_manual')
    result = TariffQuoteService(auth).quote({'id': 1}, payload)
    assert result['estimacion_id'] == '11' and result['total'] == 24.5
    assert result['tarifa_id'] == '9' and result['volumen_m3'] == 15
    assert result['volumen_medido_declarado_l'] == 12000
    assert result['volumen_pronosticado_declarado_l'] == 3000
    assert saved[0][1] == 'simulado' and saved[0][2]['fuente_pronostico'] == 'escenario_manual'
