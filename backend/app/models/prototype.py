"""Manifiesto técnico de un modelo físico, no suministrado por el usuario final."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

UNITS = {'caudal_lmin': 'L/min', 'contador_l': 'L', 'nivel_cm': 'cm',
         'presion_kpa': 'kPa', 'ph': 'pH', 'turbidez_ntu': 'NTU'}
SENSOR_MAGNITUDES = {'caudal': {'caudal_lmin', 'contador_l'}, 'nivel': {'nivel_cm'},
                     'presion': {'presion_kpa'}, 'ph': {'ph'}, 'turbidez': {'turbidez_ntu'}}


def supports_channel(capabilities, canal, sensor_type):
    return any(item['canal'] == canal and item['magnitud'] in SENSOR_MAGNITUDES[sensor_type]
               for item in capabilities['canales'])


class PrototypeChannel(BaseModel):
    model_config = ConfigDict(extra='forbid')
    canal: str = Field(pattern=r'^[a-z][a-z0-9_-]{0,39}$')
    magnitud: Literal['caudal_lmin', 'contador_l', 'nivel_cm', 'presion_kpa', 'ph', 'turbidez_ntu']
    unidad: str = Field(min_length=1, max_length=16)

    @model_validator(mode='after')
    def correct_unit(self):
        if self.unidad != UNITS[self.magnitud]:
            raise ValueError('Unidad incompatible con magnitud.')
        return self


class PrototypeModel(BaseModel):
    model_config = ConfigDict(extra='forbid')
    codigo: str = Field(pattern=r'^[A-Z0-9][A-Z0-9._:-]{0,79}$')
    nombre: str = Field(min_length=1, max_length=160)
    revision_hardware: str = Field(min_length=1, max_length=40)
    protocolo_version: str = Field(min_length=1, max_length=40)
    cadencia_s: int = Field(ge=1, le=3600)
    canales: list[PrototypeChannel] = Field(min_length=1, max_length=40)

    @model_validator(mode='after')
    def unique_channels(self):
        names = [channel.canal for channel in self.canales]
        if len(names) != len(set(names)):
            raise ValueError('Canales duplicados.')
        return self
