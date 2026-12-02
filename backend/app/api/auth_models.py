import os
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', hide_input_in_errors=True)


class LoginInput(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator('email', mode='before')
    @classmethod
    def local_alias(cls, value):
        # Solo para presentaciones locales: LOGIN_ALIAS_DOMAIN=example.com permite
        # escribir "admin" en vez de "admin@example.com". Vacío en producción.
        domain = os.environ.get('LOGIN_ALIAS_DOMAIN', '').strip()
        if domain and isinstance(value, str) and value.strip() and '@' not in value:
            return f'{value.strip()}@{domain}'
        return value

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value):
        value = str(value).strip().lower()
        if len(value) > 254:
            raise ValueError('Correo demasiado largo.')
        return value


class RegistroInput(LoginInput):
    nombre: str = Field(min_length=1, max_length=160)
    password: SecretStr = Field(min_length=8, max_length=128)

    @field_validator('nombre')
    @classmethod
    def name_not_blank(cls, value):
        if not value.strip():
            raise ValueError('Nombre requerido.')
        return value.strip()


class RefreshInput(Input):
    refresh_token: SecretStr = Field(min_length=32, max_length=512)


class PerfilInput(Input):
    nombre: str = Field(min_length=1, max_length=160)

    @field_validator('nombre')
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError('Nombre requerido.')
        return value.strip()


class PasswordInput(Input):
    password_actual: SecretStr = Field(min_length=1, max_length=128)
    password_nueva: SecretStr = Field(min_length=8, max_length=128)


Id = Annotated[str, Field(pattern=r'^[1-9][0-9]{0,19}$')]


class UsuarioOutput(BaseModel):
    id: str
    nombre: str
    email: str
    email_verificado: bool
    activo: bool


class SesionOutput(BaseModel):
    access_token: str
    token_type: str = 'Bearer'
    expires_in: int
    usuario: UsuarioOutput


class SesionAndroidOutput(SesionOutput):
    refresh_token: str
