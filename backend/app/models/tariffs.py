from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TariffTramo(BaseModel):
    model_config = ConfigDict(extra='forbid')

    desde_m3: float = Field(default=0.0, ge=0)
    hasta_m3: float | None = Field(default=None, gt=0)
    precio_m3: float = Field(ge=0)
    concepto: str = Field(min_length=1, max_length=120)

    @model_validator(mode='after')
    def validate_range(self):
        if self.hasta_m3 is not None and self.hasta_m3 <= self.desde_m3:
            raise ValueError('hasta_m3 debe ser mayor que desde_m3')
        return self


class TariffPlan(BaseModel):
    model_config = ConfigDict(extra='forbid')

    empresa_id: str = Field(min_length=1, max_length=80)
    categoria: str = Field(min_length=1, max_length=80)
    vigente_desde: date
    vigente_hasta: date | None = None
    cargo_fijo: float = Field(default=0.0, ge=0)
    moneda: str = Field(default='CLP', min_length=2, max_length=8)
    fuente_url: str = Field(default='tarifa-interna-demo', min_length=1, max_length=500)
    tramos: list[TariffTramo]

    @model_validator(mode='after')
    def validate_timeline(self):
        if self.vigente_hasta is not None and self.vigente_hasta <= self.vigente_desde:
            raise ValueError('vigente_hasta debe ser posterior a vigente_desde')
        if not self.tramos:
            raise ValueError('tarifa requiere al menos un tramo')
        ordered = sorted(self.tramos, key=lambda tramo: tramo.desde_m3)
        for index, tramo in enumerate(ordered):
            if index > 0 and ordered[index - 1].hasta_m3 is not None:
                previous_end = ordered[index - 1].hasta_m3
                if tramo.desde_m3 < previous_end:
                    raise ValueError('los tramos de una tarifa no pueden solaparse')
        return self
