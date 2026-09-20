from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.auth_models import (Id, LoginInput, PasswordInput, PerfilInput, RefreshInput,
                                 RegistroInput, SesionAndroidOutput, SesionOutput, UsuarioOutput)
from app.core.errors import ErrorResponse, ServiceError
from app.core.security import invalid_session, now_utc
from app.services.auth import public_user
from app.services.access import AccessService

router = APIRouter(prefix='/api/v1', tags=['identidad y acceso'],
                   responses={code: {'model': ErrorResponse} for code in (400,401,403,404,409,422,429,500,503)})
bearer = HTTPBearer(auto_error=False)


def service(request: Request):
    auth = getattr(request.app.state, 'auth', None)
    if auth is None:
        raise ServiceError(503, 'AUTH_NO_CONFIGURADA', 'Autenticación no configurada.')
    auth.configured()
    return auth


def current_user(request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]):
    auth = service(request)
    if credentials is None or credentials.scheme.lower() != 'bearer':
        raise invalid_session()
    return auth.authenticate(credentials.credentials)


def ip(request):
    # No confiar directamente en X-Forwarded-For. Configurar proxy confiable al desplegar.
    return request.client.host if request.client else 'desconocido'


def check_origin(request):
    if request.headers.get('origin') not in request.app.state.settings.cors_origins:
        raise ServiceError(403, 'ORIGEN_NO_PERMITIDO', 'Origen no permitido.')


def cookies(response, auth, result):
    seconds = max(0, int((result['_expiry'] - now_utc()).total_seconds()))
    for name, value, http_only in [('refresh_token',result['refresh_token'],True),
                                   ('csrf_token',auth.csrf(result['_sid']),False)]:
        response.set_cookie(name, value, max_age=seconds, httponly=http_only,
                            secure=True, samesite='strict',
                            path='/api/v1/auth/web' if http_only else '/')


def clear_cookies(response):
    for name in ('refresh_token','csrf_token'):
        response.delete_cookie(name, path='/api/v1/auth/web' if name=='refresh_token' else '/', secure=True,
                               httponly=name=='refresh_token', samesite='strict')


@router.post('/auth/registro', response_model=UsuarioOutput, status_code=201)
def register(body: RegistroInput, request: Request):
    return service(request).register(body, ip(request))


@router.post('/auth/android/login', response_model=SesionAndroidOutput)
def android_login(body: LoginInput, request: Request):
    return service(request).login(body, 'android', ip(request))


@router.post('/auth/web/login', response_model=SesionOutput)
def web_login(body: LoginInput, request: Request, response: Response):
    check_origin(request)
    auth = service(request)
    result = auth.login(body, 'web', ip(request))
    cookies(response, auth, result)
    return result


@router.post('/auth/android/refresh', response_model=SesionAndroidOutput)
def android_refresh(body: RefreshInput, request: Request):
    return service(request).refresh(body.refresh_token.get_secret_value(), 'android', ip(request))


@router.post('/auth/web/refresh', response_model=SesionOutput)
def web_refresh(request: Request, response: Response):
    check_origin(request)
    token = request.cookies.get('refresh_token','')
    if not 32 <= len(token) <= 512:
        raise invalid_session()
    auth = service(request)
    result = auth.refresh(token, 'web', ip(request), request.headers.get('x-csrf-token'))
    cookies(response, auth, result)
    return result


@router.post('/auth/logout', status_code=204)
def logout(request: Request, response: Response, user=Depends(current_user)):
    service(request).logout(user)
    clear_cookies(response)


@router.get('/perfil', response_model=UsuarioOutput)
def profile(user=Depends(current_user)):
    return public_user(user)


@router.patch('/perfil', response_model=UsuarioOutput)
def update_profile(body: PerfilInput, request: Request, user=Depends(current_user)):
    return service(request).profile_update(user, body.nombre)


@router.post('/perfil/password', status_code=204)
def change_password(body: PasswordInput, request: Request, response: Response, user=Depends(current_user)):
    service(request).password_change(user, body, ip(request))
    clear_cookies(response)


@router.get('/organizaciones')
def organizations(request: Request, user=Depends(current_user),
                  limite: int=Query(50,ge=1,le=100), cursor: str | None=Query(None,max_length=512)):
    return AccessService(service(request)).organizations(user,limite,cursor)


def sql_id(value):
    number = int(value)
    if number > 18446744073709551615:
        raise ServiceError(422,'VALIDACION','Identificador fuera de rango.')
    return number


@router.get('/organizaciones/{organizacion_id}/miembros')
def members(organizacion_id: Id, request: Request, user=Depends(current_user),
            limite: int=Query(50,ge=1,le=100), cursor: str | None=Query(None,max_length=512)):
    return AccessService(service(request)).members(user,sql_id(organizacion_id),limite,cursor)


@router.get('/organizaciones/{organizacion_id}/instalaciones/{instalacion_id}')
def installation(organizacion_id: Id, instalacion_id: Id, request: Request, user=Depends(current_user)):
    return AccessService(service(request)).installation(user,sql_id(organizacion_id),sql_id(instalacion_id))
