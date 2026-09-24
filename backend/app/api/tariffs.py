from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.api.auth import current_user, service
from app.models.tariffs import TariffPlan
from app.services.tariff_quote import TariffQuoteService
from app.services.tariffs import estimate_cost

router = APIRouter(prefix='/api/v1/tarifas', tags=['tarifas'])


class TariffEstimateRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')

    volumen_l: float = Field(ge=0)
    tarifa: TariffPlan


class ContractQuoteRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    contrato_id: int = Field(gt=0)
    origen: Literal['real', 'simulado']
    volumen_medido_l: Decimal = Field(ge=0, le=10**12)
    volumen_pronosticado_l: Decimal = Field(default=Decimal('0'), ge=0, le=10**12)
    fuente_pronostico: str = Field(default='sin_pronostico', min_length=3, max_length=160)

    @model_validator(mode='after')
    def source_required(self):
        if self.volumen_pronosticado_l and self.fuente_pronostico == 'sin_pronostico':
            raise ValueError('Indique la fuente del volumen pronosticado.')
        return self


@router.post('/estimacion')
def estimate_tariff(payload: TariffEstimateRequest):
    return estimate_cost(payload.volumen_l, payload.tarifa)


@router.post('/contratos/estimacion')
def estimate_contract(payload: ContractQuoteRequest, request: Request, user=Depends(current_user)):
    return TariffQuoteService(service(request)).quote(user, payload)
