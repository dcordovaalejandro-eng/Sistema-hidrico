from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ServiceError
from app.repositories.database import DatabaseRepository


class ReadinessService:
    def __init__(self, repository: DatabaseRepository, expected: str):
        self.repository = repository
        self.expected = expected

    def check(self) -> None:
        try:
            versions = self.repository.schema_versions()
        except SQLAlchemyError:
            # No propagar mensajes DB que pueden contener hosts/SQL/credenciales.
            raise ServiceError(503, 'SERVICIO_NO_DISPONIBLE',
                               'La base de datos no está disponible.') from None
        expected = [f'{number:03d}' for number in range(1, int(self.expected) + 1)]
        if versions != expected:
            raise ServiceError(503, 'ESQUEMA_NO_COMPATIBLE',
                               'La versión del esquema no es compatible.')
