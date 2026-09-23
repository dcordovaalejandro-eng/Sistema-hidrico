from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.models.tariffs import TariffPlan
from app.services.tariffs import estimate_cost

router = APIRouter(prefix='/api/v1/tarifas', tags=['tarifas'])


class TariffEstimateRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')

    volumen_l: float = Field(ge=0)
    tarifa: TariffPlan


@router.post('/estimacion')
def estimate_tariff(payload: TariffEstimateRequest):
    return estimate_cost(payload.volumen_l, payload.tarifa)
