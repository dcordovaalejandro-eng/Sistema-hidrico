from __future__ import annotations

from typing import Any

from app.models.tariffs import TariffPlan, TariffTramo

__all__ = ['TariffPlan', 'TariffTramo', 'estimate_cost', 'estimate_cost_from_forecast', 'liters_to_m3']


def liters_to_m3(liters: float | int) -> float:
    if liters < 0:
        raise ValueError('volumen en litros no puede ser negativo')
    return float(liters) / 1000.0


def estimate_cost(volume_liters: float | int, tariff: TariffPlan | dict[str, Any]) -> dict[str, Any]:
    if isinstance(tariff, dict):
        tariff = TariffPlan.model_validate(tariff)

    if volume_liters < 0:
        raise ValueError('volumen en litros no puede ser negativo')

    volume_m3 = liters_to_m3(volume_liters)
    cargo_fijo = float(tariff.cargo_fijo)
    remaining = volume_m3
    subtotal_consumo = 0.0
    detalle: list[dict[str, Any]] = []

    for tramo in sorted(tariff.tramos, key=lambda item: item.desde_m3):
        if remaining <= 0:
            break

        tramo_start = float(tramo.desde_m3)
        tramo_end = float(tramo.hasta_m3) if tramo.hasta_m3 is not None else float('inf')
        quantity = max(0.0, min(volume_m3, tramo_end) - tramo_start)
        if quantity <= 0:
            continue

        quantity = min(quantity, remaining)
        amount = quantity * float(tramo.precio_m3)
        subtotal_consumo += amount
        detalle.append({
            'concepto': tramo.concepto,
            'desde_m3': tramo_start,
            'hasta_m3': None if tramo.hasta_m3 is None else float(tramo.hasta_m3),
            'cantidad_m3': round(quantity, 3),
            'precio_m3': float(tramo.precio_m3),
            'importe': round(amount, 2),
        })
        remaining -= quantity

    total = cargo_fijo + subtotal_consumo
    return {
        'volumen_m3': round(volume_m3, 3),
        'cargo_fijo': round(cargo_fijo, 2),
        'subtotal_consumo': round(subtotal_consumo, 2),
        'total': round(total, 2),
        'moneda': tariff.moneda,
        'fuente': tariff.fuente_url,
        'desglose': detalle,
    }


def estimate_cost_from_forecast(predicted_volume_liters: float | int, tariff: TariffPlan | dict[str, Any]) -> dict[str, Any]:
    if predicted_volume_liters < 0:
        raise ValueError('volumen pronosticado no puede ser negativo')
    estimate = estimate_cost(predicted_volume_liters, tariff)
    estimate['fuente_prediccion'] = 'forecast-h1'
    estimate['volumen_pronosticado_l'] = float(predicted_volume_liters)
    return estimate


Tariff = TariffPlan
