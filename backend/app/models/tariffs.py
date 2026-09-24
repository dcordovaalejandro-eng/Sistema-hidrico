from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TariffTramo(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    desde_m3: Decimal = Field(default=Decimal('0'), ge=0)
    hasta_m3: Decimal | None = Field(default=None, gt=0)
    precio_m3: Decimal = Field(ge=0)
    concepto: str = Field(min_length=1, max_length=120)

    @model_validator(mode='after')
    def validate_range(self):
        if self.hasta_m3 is not None and self.hasta_m3 <= self.desde_m3:
            raise ValueError('hasta_m3 debe ser mayor que desde_m3')
        return self


class FixedConcept(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    concepto: str = Field(min_length=1, max_length=120)
    importe: Decimal = Field(ge=0)


class TariffRules(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    schema_version: Literal[1] = 1
    conceptos_fijos: list[FixedConcept] = Field(default_factory=list)
    impuesto_porcentaje: Decimal = Field(default=Decimal('0'), ge=0, le=100)


class TariffPlan(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    tarifa_id: str | None = None
    empresa_id: str = Field(min_length=1, max_length=80)
    categoria: str = Field(min_length=1, max_length=80)
    vigente_desde: date
    vigente_hasta: date | None = None
    cargo_fijo: Decimal = Field(default=Decimal('0'), ge=0)
    moneda: str = Field(default='PEN', pattern=r'^[A-Z]{3}$')
    fuente_url: str = Field(min_length=1, max_length=500)
    reglas: TariffRules = Field(default_factory=TariffRules)
    tramos: list[TariffTramo]

    @model_validator(mode='after')
    def validate_timeline(self):
        if self.vigente_hasta is not None and self.vigente_hasta <= self.vigente_desde:
            raise ValueError('vigente_hasta debe ser posterior a vigente_desde')
        if not self.tramos:
            raise ValueError('tarifa requiere al menos un tramo')
        ordered = sorted(self.tramos, key=lambda tramo: tramo.desde_m3)
        if ordered[0].desde_m3 != 0:
            raise ValueError('el primer tramo debe empezar en 0 m³')
        for index, tramo in enumerate(ordered):
            if index > 0:
                previous_end = ordered[index - 1].hasta_m3
                if previous_end is None or tramo.desde_m3 != previous_end:
                    raise ValueError('los tramos deben ser contiguos y no solaparse')
        return self
