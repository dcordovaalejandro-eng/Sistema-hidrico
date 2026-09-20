from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from app.core.config import Settings


def create_database_engine(settings: Settings) -> Engine:
    engine = create_engine(
        settings.database_url(), pool_pre_ping=True, pool_recycle=1800,
        pool_size=5, max_overflow=0, pool_timeout=3, echo=False,
        hide_parameters=True,
        connect_args={'connect_timeout': settings.db_connect_timeout,
                      'read_timeout': 5, 'write_timeout': 5},
    )

    @event.listens_for(engine, 'connect')
    def utc_connection(dbapi_connection, _record):
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET time_zone = '+00:00'")

    return engine


class DatabaseRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def schema_versions(self) -> list[str]:
        # Lectura sin DDL ni escrituras. SELECT también confirma conectividad.
        with self.engine.connect() as connection:
            return list(connection.execute(
                text('SELECT version FROM esquema_versiones ORDER BY version')
            ).scalars())
