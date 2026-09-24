from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


Magnitude = Literal['caudal_lmin', 'contador_l', 'nivel_cm', 'presion_kpa', 'ph', 'turbidez_ntu']
Quality = Literal['valida', 'sospechosa', 'invalida', 'sin_dato']


class Reading(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    canal: str = Field(min_length=1, max_length=40)
    magnitud: Magnitude
    valor: float | None
    calidad: Quality
    error_codigo: str | None = Field(default=None, min_length=1, max_length=50)
    contador_epoch: int | None = Field(default=None, ge=0, le=4294967295)

    @model_validator(mode='after')
    def validate_quality(self):
        if self.calidad in ('valida', 'sospechosa') and (self.valor is None or self.valor < 0):
            raise ValueError('Una lectura válida requiere un valor no negativo.')
        if self.calidad == 'sin_dato' and self.valor is not None:
            raise ValueError('Una lectura sin dato debe tener valor nulo.')
        if self.calidad in ('invalida', 'sin_dato') and not self.error_codigo:
            raise ValueError('La lectura inválida o sin dato requiere error_codigo.')
        if self.magnitud == 'contador_l' and self.contador_epoch is None:
            raise ValueError('contador_l requiere contador_epoch.')
        if self.magnitud != 'contador_l' and self.contador_epoch is not None:
            raise ValueError('contador_epoch solo aplica a contador_l.')
        return self


class IoTMessage(BaseModel):
    model_config = ConfigDict(extra='forbid')

    schema_version: Literal[1]
    uid: str = Field(pattern=r'^[A-Z0-9][A-Z0-9._:-]{0,79}$')
    boot_id: str = Field(pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
    secuencia: str = Field(pattern=r'^(0|[1-9][0-9]{0,19})$')
    tipo: Literal['telemetria', 'estado']
    capturado_en: AwareDatetime | None
    reloj_valido: bool
    origen: Literal['real', 'simulado']
    lecturas: list[Reading] = Field(max_length=32)

    @field_validator('capturado_en', mode='before')
    @classmethod
    def utc_millis(cls, value):
        if value is None:
            return value
        if not isinstance(value, str) or not value.endswith('Z'):
            raise ValueError('capturado_en debe estar en UTC con sufijo Z.')
        fraction = value.split('.', 1)[1][:-1] if '.' in value else ''
        if len(fraction) > 3:
            raise ValueError('capturado_en admite como máximo milisegundos.')
        return value

    @model_validator(mode='after')
    def validate_message(self):
        if self.reloj_valido and self.capturado_en is None:
            raise ValueError('reloj_valido requiere capturado_en.')
        if self.tipo == 'telemetria' and not self.lecturas:
            raise ValueError('telemetria requiere al menos una lectura.')
        if self.tipo == 'estado' and self.lecturas:
            raise ValueError('estado no admite lecturas.')
        if len({(r.canal, r.magnitud) for r in self.lecturas}) != len(self.lecturas):
            raise ValueError('No se permiten canales y magnitudes repetidos.')
        return self


class Reception(BaseModel):
    schema_version: Literal[1] = 1
    uid: str
    boot_id: str
    secuencia: str
    estado: Literal['persistido', 'duplicado']
    mensaje_id: str
    recibido_en: datetime
