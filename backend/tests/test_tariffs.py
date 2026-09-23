from datetime import date

from app.services.tariffs import TariffPlan, TariffTramo, estimate_cost, estimate_cost_from_forecast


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

    resultado = estimate_cost_from_forecast(8000, tarifa)

    assert resultado['volumen_m3'] == 8.0
    assert resultado['cargo_fijo'] == 500.0
    assert resultado['total'] == 500.0 + 5 * 1000.0 + 3 * 1500.0
    assert resultado['fuente'] == 'https://ejemplo.test/tarifa-demo'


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
