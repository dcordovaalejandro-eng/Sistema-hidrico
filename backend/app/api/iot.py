from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.auth import service
from app.api.iot_models import IoTMessage
from app.core.errors import ErrorResponse, ServiceError
from app.services.iot import IoTService


router = APIRouter(prefix='/api/v1/iot', tags=['iot'],
                   responses={n: {'model': ErrorResponse} for n in (400, 401, 409, 422, 503)})
bearer = HTTPBearer(auto_error=False)


def receive(message: IoTMessage, request: Request, response: Response,
            credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]):
    if credentials is None or credentials.scheme.lower() != 'bearer' or not credentials.credentials:
        raise ServiceError(401, 'DISPOSITIVO_NO_AUTORIZADO', 'Credencial de dispositivo inválida.')
    result, status = IoTService(service(request)).receive(message, credentials.credentials)
    response.status_code = status
    return result


router.add_api_route('/mensajes', receive, methods=['POST'], operation_id='recibir_iot',
                     status_code=201)
