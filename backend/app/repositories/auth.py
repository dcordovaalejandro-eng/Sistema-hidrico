import json
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from app.core.errors import ServiceError


def one(connection, sql, **params):
    return connection.execute(text(sql), params).mappings().first()


def run(connection, sql, **params):
    return connection.execute(text(sql), params)


def audit(connection, user, action, entity, entity_id, org=None, detail=None):
    run(connection, '''INSERT INTO auditoria
        (organizacion_id,usuario_id,accion,entidad,entidad_id,detalle_json)
        VALUES(:org,:user,:action,:entity,:entity_id,CAST(:detail AS JSONB))''', org=org, user=user,
        action=action, entity=entity, entity_id=str(entity_id),
        detail=json.dumps(detail if detail is not None else {'schema_version': 1}))


class AuthRepository:
    def __init__(self, engine):
        self.engine = engine

    @contextmanager
    def transaction(self):
        try:
            with self.engine.begin() as connection:
                yield connection
        except IntegrityError:
            raise ServiceError(409, 'CONFLICTO', 'El recurso ya existe o cambió de estado.') from None
        except SQLAlchemyError:
            raise ServiceError(503, 'SERVICIO_NO_DISPONIBLE', 'Servicio temporalmente no disponible.') from None
