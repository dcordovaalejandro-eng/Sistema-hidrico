import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.errors import ServiceError

password_hasher = PasswordHasher()
# Verificación de costo similar cuando el correo no existe.
DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def now_utc():
    value = datetime.now(timezone.utc).replace(tzinfo=None)
    return value.replace(microsecond=value.microsecond // 1000 * 1000)


def verify_password(encoded, plain):
    try:
        return password_hasher.verify(encoded, plain)
    except (VerificationError, InvalidHashError):
        return False


def token_hash(token):
    return hashlib.sha256(token.encode()).digest()


def secret_digest(key, scope, value):
    return hmac.new(key.encode(), (scope + ':' + value).encode(), hashlib.sha256).digest()


def invalid_session():
    return ServiceError(401, 'SESION_INVALIDA', 'Credencial o sesión inválida.')


def decode_access(token, settings):
    try:
        payload = jwt.decode(token, settings.jwt_secret.get_secret_value(), algorithms=['HS256'],
                             issuer=settings.jwt_issuer, audience=settings.jwt_audience,
                             options={'require': ['exp', 'iat', 'nbf', 'sub', 'sid', 'iss', 'aud']})
        UUID(payload['sid'])
        if not isinstance(payload['sub'], str) or not payload['sub'].isdigit():
            raise ValueError('subject')
        if not 1 <= int(payload['sub']) <= 18446744073709551615:
            raise ValueError('subject')
        return payload
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError, AttributeError):
        raise invalid_session() from None
