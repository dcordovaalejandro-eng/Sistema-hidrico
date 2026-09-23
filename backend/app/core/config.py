from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / '.env', env_file_encoding='utf-8',
        extra='forbid', hide_input_in_errors=True,
    )
    app_env: Literal['development', 'test', 'pilot'] = 'development'
    db_host: str = '127.0.0.1'
    db_port: int = Field(default=3306, ge=1, le=65535)
    db_name: str = Field(default='sistema_hidrico', pattern=r'^[a-z][a-z0-9_]{0,47}$')
    db_user: str = 'hidrico_api'
    db_password: SecretStr = SecretStr('')
    db_connect_timeout: int = Field(default=3, ge=1, le=30)
    expected_schema_version: Literal['005'] = '005'
    diagnostics_token: SecretStr = SecretStr('')
    cors_origins: list[str] = []
    jwt_secret: SecretStr = SecretStr('')
    jwt_issuer: str = 'sistema-hidrico'
    jwt_audience: str = 'hidrico-clientes'
    access_token_seconds: int = Field(default=900, ge=60, le=3600)
    session_days: int = Field(default=7, ge=1, le=30)
    auth_attempts: int = Field(default=5, ge=1, le=100)
    auth_window_seconds: int = Field(default=900, ge=60, le=3600)
    smtp_host: str = ''
    smtp_port: int = Field(default=465,ge=1,le=65535)
    smtp_user: str = ''
    smtp_password: SecretStr = SecretStr('')
    smtp_from: str = ''
    public_web_url: str = 'https://localhost'

    @field_validator('jwt_secret')
    @classmethod
    def strong_signing_key(cls, value: SecretStr) -> SecretStr:
        if value.get_secret_value() and len(value.get_secret_value().encode()) < 32:
            raise ValueError('JWT_SECRET requiere al menos 32 bytes aleatorios.')
        return value

    @field_validator('cors_origins')
    @classmethod
    def exact_origins(cls, values: list[str]) -> list[str]:
        from urllib.parse import urlsplit
        for value in values:
            parsed = urlsplit(value)
            if (parsed.scheme not in ('http', 'https') or not parsed.netloc
                    or parsed.path or parsed.query or parsed.fragment
                    or parsed.username or parsed.password or '*' in value):
                raise ValueError('CORS requiere orígenes HTTP(S) exactos sin path.')
        return values

    def database_url(self) -> URL:
        return URL.create('mysql+pymysql', username=self.db_user,
                          password=self.db_password.get_secret_value(),
                          host=self.db_host, port=self.db_port, database=self.db_name,
                          query={'charset': 'utf8mb4'})
