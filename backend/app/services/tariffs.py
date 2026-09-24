"""Motor tarifario determinista: volumen -> importe, nunca dinero desde ML."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.models.tariffs import TariffPlan, TariffTramo

__all__ = ['TariffPlan', 'TariffTramo', 'estimate_cost', 'estimate_cost_from_forecast', 'liters_to_m3']
CENT = Decimal('0.01')


def _decimal(value):
    value = Decimal(str(value))
    if not value.is_finite() or value < 0:
        raise ValueError('El volumen o importe debe ser finito y no negativo.')
    return value


def _money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def liters_to_m3(liters: float | int | Decimal) -> Decimal:
    return _decimal(liters) / Decimal('1000')


def estimate_cost(volume_liters: float | int | Decimal, tariff: TariffPlan | dict[str, Any],
                  as_of: date | None = None) -> dict[str, Any]:
    if isinstance(tariff, dict):
        tariff = TariffPlan.model_validate(tariff)
    if as_of is not None and (as_of < tariff.vigente_desde or
                              (tariff.vigente_hasta is not None and as_of >= tariff.vigente_hasta)):
        raise ValueError('La tarifa no está vigente para la fecha indicada.')
    volume_m3 = liters_to_m3(volume_liters)
    details = []
    subtotal = Decimal('0')
    for tramo in sorted(tariff.tramos, key=lambda item: item.desde_m3):
        upper = tramo.hasta_m3 if tramo.hasta_m3 is not None else volume_m3
        quantity = max(Decimal('0'), min(volume_m3, upper) - tramo.desde_m3)
        if quantity:
            amount = _money(quantity * tramo.precio_m3)
            details.append({'concepto': tramo.concepto, 'desde_m3': float(tramo.desde_m3),
                            'hasta_m3': float(tramo.hasta_m3) if tramo.hasta_m3 is not None else None,
                            'cantidad_m3': float(quantity), 'precio_m3': float(tramo.precio_m3),
                            'importe': float(amount)})
            subtotal += amount
    final_tramo = max(tariff.tramos, key=lambda item: item.desde_m3)
    if final_tramo.hasta_m3 is not None and volume_m3 > final_tramo.hasta_m3:
        raise ValueError('La tarifa no cubre el volumen solicitado.')
    fixed = _money(tariff.cargo_fijo)
    extras = [{'concepto': item.concepto, 'importe': float(_money(item.importe))}
              for item in tariff.reglas.conceptos_fijos]
    extras_total = sum((_money(item.importe) for item in tariff.reglas.conceptos_fijos), Decimal('0'))
    taxable = subtotal + fixed + extras_total
    tax = _money(taxable * tariff.reglas.impuesto_porcentaje / Decimal('100'))
    total = taxable + tax
    return {'volumen_l': float(_decimal(volume_liters)), 'volumen_m3': float(volume_m3),
            'cargo_fijo': float(fixed), 'subtotal_consumo': float(subtotal),
            'conceptos_fijos': extras, 'impuesto_porcentaje': float(tariff.reglas.impuesto_porcentaje),
            'impuesto': float(tax), 'total': float(total), 'moneda': tariff.moneda,
            'tarifa_id': tariff.tarifa_id, 'empresa_id': tariff.empresa_id,
            'categoria': tariff.categoria, 'vigente_desde': tariff.vigente_desde.isoformat(),
            'vigente_hasta': tariff.vigente_hasta.isoformat() if tariff.vigente_hasta else None,
            'fuente': tariff.fuente_url, 'reglas_version': tariff.reglas.schema_version,
            'fuente_estado': 'no_verificada_por_sistema',
            'redondeo': 'HALF_UP_2_decimales_por_concepto', 'desglose': details,
            'aviso': 'Estimación orientativa; no es un recibo oficial.'}


def estimate_cost_from_forecast(predicted_volume_liters: float | int | Decimal,
                                tariff: TariffPlan | dict[str, Any], source: str) -> dict[str, Any]:
    if not source.strip():
        raise ValueError('Debe identificarse la fuente del pronóstico.')
    estimate = estimate_cost(predicted_volume_liters, tariff)
    estimate['fuente_prediccion'] = source
    estimate['volumen_pronosticado_l'] = float(_decimal(predicted_volume_liters))
    return estimate
