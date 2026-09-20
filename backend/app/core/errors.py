from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra='forbid')
    campo: str
    codigo: str


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra='forbid')
    codigo: str
    mensaje: str
    request_id: UUID
    detalles: list[ErrorDetail]


class ServiceError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message
        super().__init__(code)
