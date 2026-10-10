from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, SecretStr, field_validator, model_validator

from app.api.auth_models import Input
from app.models.analytics import Thresholds


def identifier(value):
    if not isinstance(value,str) or not value.isascii() or not value.isdigit() or value.startswith('0'):
        raise ValueError('ID decimal en texto requerido.')
    if int(value)>18446744073709551615:
        raise ValueError('ID fuera de rango.')
    return value


Identifier=Annotated[str,BeforeValidator(identifier)]
Name=Annotated[str,Field(min_length=1,max_length=160)]
Role=Literal['administrador','operador','analista','lector']


def utc(value):
    if not isinstance(value,str) or not value.endswith('Z'):
        raise ValueError('Fecha UTC con Z requerida.')
    part=value[:-1].split('.')
    if len(part)>1 and len(part[-1])>3:
        raise ValueError('Máximo milisegundos.')
    result=datetime.fromisoformat(value)
    return result.replace(tzinfo=None)


Utc=Annotated[datetime,BeforeValidator(utc)]


class OrganizationInput(Input):
    nombre: Name
    tipo: Literal['hogar','empresa','institucion']


class MemberPatch(Input):
    rol: Role | None=None
    activo: bool | None=None

    @model_validator(mode='after')
    def meaningful(self):
        if not self.model_fields_set or any(getattr(self,k) is None for k in self.model_fields_set):
            raise ValueError('Enviar rol o activo no nulos.')
        return self


class InstallationInput(Input):
    nombre: Name
    sector_id: Identifier
    zona_horaria: Literal['America/Lima']='America/Lima'


class Geometry(Input):
    schema_version: Literal[1]
    tipo: Literal['seccion_constante']


class ReservoirInput(Input):
    nombre: str=Field(min_length=1,max_length=100)
    capacidad_l: Decimal=Field(gt=0,max_digits=14,decimal_places=3)
    altura_util_cm: Decimal=Field(gt=0,max_digits=10,decimal_places=3)
    geometria: Geometry

    @field_validator('capacidad_l','altura_util_cm',mode='before')
    @classmethod
    def exact_decimal(cls,value):
        if not isinstance(value,str):
            raise ValueError('Decimal exacto en texto requerido.')
        return value


class PointInput(Input):
    nombre: str=Field(min_length=1,max_length=120)
    reservorio_id: Identifier | None
    funcion: Literal['suministro','entrada_reservorio','salida_reservorio','consumo_directo','nivel']

    @model_validator(mode='after')
    def reservoir_required(self):
        if self.funcion in ('entrada_reservorio','salida_reservorio','nivel') and self.reservorio_id is None:
            raise ValueError('La función requiere reservorio.')
        return self


class SensorInput(Input):
    dispositivo_id: Identifier
    punto_id: Identifier
    canal: str=Field(min_length=1,max_length=40)
    tipo: Literal['caudal','nivel','presion','ph','turbidez']
    modelo: str | None=Field(max_length=100)


class SensorMonitoringInput(Input):
    habilitado: bool
    motivo: str=Field(min_length=8,max_length=500)
    confirmado: Literal[True]

    @field_validator('motivo')
    @classmethod
    def nonblank_reason(cls,value):
        value=value.strip()
        if len(value)<8:
            raise ValueError('Motivo requerido (minimo 8 caracteres).')
        return value


class LinkInput(Input):
    uid: str=Field(pattern=r'^[A-Z0-9][A-Z0-9._:-]{0,79}$')
    codigo_activacion: SecretStr=Field(min_length=32,max_length=512)


class CalibrationTraceability(Input):
    metodo: str=Field(min_length=2,max_length=120)
    patron_referencia: str=Field(min_length=2,max_length=200)
    proxima_calibracion: date

    @field_validator('metodo','patron_referencia')
    @classmethod
    def nonblank(cls,value):
        value=value.strip()
        if len(value)<2:
            raise ValueError('Metodo y patron de referencia son obligatorios.')
        return value


class CalibrationParameters(Input):
    schema_version: Literal[1]
    magnitud: Literal['caudal_lmin','contador_l','nivel_cm','presion_kpa','ph','turbidez_ntu']
    factor: float=Field(gt=0,allow_inf_nan=False)
    offset: float=Field(allow_inf_nan=False)
    minimo: float=Field(allow_inf_nan=False)
    maximo: float=Field(allow_inf_nan=False)
    incertidumbre: float=Field(ge=0,allow_inf_nan=False)
    trazabilidad: CalibrationTraceability

    @model_validator(mode='after')
    def ordered(self):
        if self.minimo>self.maximo:
            raise ValueError('Rango invertido.')
        return self


class CalibrationInput(Input):
    vigente_desde: Utc
    vigente_hasta: Utc | None
    parametros: CalibrationParameters

    @model_validator(mode='after')
    def ordered(self):
        if self.vigente_hasta is not None and self.vigente_hasta<=self.vigente_desde:
            raise ValueError('Vigencia invertida.')
        if self.parametros.trazabilidad.proxima_calibracion<=self.vigente_desde.date():
            raise ValueError('La proxima calibracion debe ser posterior a su vigencia inicial.')
        return self


class Rule(Input):
    tipo: Literal['flujo_continuo','consumo_inusual','nivel_bajo']
    punto_id: Identifier
    habilitada: bool
    umbral: float=Field(ge=0,allow_inf_nan=False)
    unidad: Literal['litros_minuto','litros_hora','porcentaje']
    duracion_s: int=Field(ge=1,le=86400)
    min_observaciones: int=Field(ge=1,le=1000000)

    @model_validator(mode='after')
    def units(self):
        expected={'flujo_continuo':'litros_minuto','consumo_inusual':'litros_hora','nivel_bajo':'porcentaje'}
        if self.unidad!=expected[self.tipo] or (self.tipo=='nivel_bajo' and self.umbral>100):
            raise ValueError('Unidad o umbral incompatible.')
        return self


class ConfigurationParameters(Input):
    schema_version: Literal[1]
    cadencia_s: int=Field(ge=1,le=3600)
    desconexion_s: int=Field(ge=10,le=86400)
    reglas: list[Rule]=Field(max_length=100)
    analytics: Thresholds = Field(default_factory=Thresholds)

    @model_validator(mode='after')
    def coherent(self):
        if self.desconexion_s<=self.cadencia_s:
            raise ValueError('Desconexión debe superar cadencia.')
        keys=[(r.tipo,r.punto_id) for r in self.reglas]
        if len(keys)!=len(set(keys)):
            raise ValueError('Regla duplicada.')
        return self


class ConfigurationInput(Input):
    vigente_desde: Utc
    parametros: ConfigurationParameters
