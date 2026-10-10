"""Contratos analíticos. Las tablas se administran mediante migraciones SQL."""
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

Variable = Literal['consumo_l', 'nivel_cm', 'presion_kpa', 'caudal_lmin', 'ph', 'turbidez_ntu']
Severity = Literal['low', 'medium', 'high', 'critical']
AlertType = Literal['nivel_bajo', 'consumo_alto', 'presion_baja', 'fuga_posible', 'calidad_agua', 'sensor_anomalo']


class AnalyticsQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    instalacion_id: int = Field(gt=0, le=9223372036854775807)
    desde: AwareDatetime | None = None
    hasta: AwareDatetime | None = None
    origen: Literal['real', 'simulado'] = 'real'
    variable: Variable | None = None
    horizonte: Literal[6, 12, 24] = 24
    severidad: Severity | None = None
    tipo_alerta: AlertType | None = None
    estado: Literal['activa', 'resuelta', 'ignorada'] | None = None
    limite: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0, le=100000)

    @field_validator('horizonte', mode='before')
    @classmethod
    def parse_horizon(cls, value):
        return int(value) if isinstance(value, str) and value in ('6', '12', '24') else value

    @model_validator(mode='after')
    def dates(self):
        self.hasta = (self.hasta or datetime.now(timezone.utc)).astimezone(timezone.utc)
        self.desde = (self.desde or self.hasta - timedelta(days=14)).astimezone(timezone.utc)
        if self.desde >= self.hasta or self.hasta - self.desde > timedelta(days=90):
            raise ValueError('El rango debe ser positivo y no superar 90 días.')
        if self.hasta > datetime.now(timezone.utc) + timedelta(minutes=1):
            raise ValueError('No se permite historia futura.')
        return self


class AlertPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    estado: Literal['activa', 'resuelta', 'ignorada']


class IncidentPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    estado: Literal['reconocida', 'resuelta', 'descartada']


class IncidentFeedback(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    etiqueta: Literal['fuga_confirmada','uso_normal','falla_sensor','falso_positivo','indeterminado']
    evidencia: dict[str, str | int | float | bool | None] = Field(default_factory=dict, max_length=20)

    @field_validator('evidencia')
    @classmethod
    def bounded_evidence(cls,value):
        if any(not key.strip() or len(key)>80 for key in value):
            raise ValueError('Claves de evidencia no válidas.')
        if any(isinstance(item,str) and len(item)>500 for item in value.values()):
            raise ValueError('La evidencia excede el tamaño permitido.')
        return value


class Thresholds(BaseModel):
    """Umbrales operativos opcionales, específicos de cada instalación."""
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    nivel_min_cm: float | None = Field(default=None, ge=0)
    presion_min_kpa: float | None = Field(default=None, ge=0)
    ph_min: float | None = Field(default=None, ge=0, le=14)
    ph_max: float | None = Field(default=None, ge=0, le=14)
    turbidez_max_ntu: float | None = Field(default=None, ge=0)
    flujo_min_lmin: float | None = Field(default=None, gt=0)
    flujo_duracion_min: int = Field(default=30, ge=5, le=1440)
    flujo_max_intervalo_s: int = Field(default=120, ge=1, le=3600)

    @model_validator(mode='after')
    def ph_order(self):
        if self.ph_min is not None and self.ph_max is not None and self.ph_min >= self.ph_max:
            raise ValueError('Rango pH inválido')
        return self


class PredictiveAlert(BaseModel):
    tipo_alerta: AlertType
    severidad: Severity
    probabilidad: float | None = Field(default=None, ge=0, le=1)
    probabilidad_metodo: str = 'no_disponible_sin_calibracion'
    ventana_horas: Literal[6, 12, 24]
    fecha_estimada: AwareDatetime
    mensaje: str
    estado: Literal['activa', 'resuelta', 'ignorada'] = 'activa'
    punto_id: str
    sensor_id: str | None = None
    variable: Variable
    limite_inferior: float
    limite_superior: float
