from secrets import compare_digest
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict

from app.core.errors import ErrorResponse, ServiceError

router = APIRouter(prefix='/health', tags=['operación'])
diagnostic_key = APIKeyHeader(name='X-Diagnostics-Token', auto_error=False)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra='forbid')
    estado: Literal['vivo', 'listo']


def require_diagnostics(request: Request,
                        token: Annotated[str | None, Security(diagnostic_key)]):
    expected = request.app.state.settings.diagnostics_token.get_secret_value()
    if not expected:
        raise ServiceError(503, 'DIAGNOSTICO_DESHABILITADO', 'Diagnóstico no configurado.')
    if token is None or not compare_digest(token.encode(), expected.encode()):
        raise ServiceError(401, 'CREDENCIAL_INVALIDA', 'Credencial de diagnóstico inválida.')


@router.get('/live', response_model=HealthResponse)
def live():
    return HealthResponse(estado='vivo')


@router.get('/ready', response_model=HealthResponse,
            dependencies=[Depends(require_diagnostics)],
            responses={401: {'model': ErrorResponse}, 503: {'model': ErrorResponse}})
def ready(request: Request):
    request.app.state.readiness.check()
    return HealthResponse(estado='listo')
