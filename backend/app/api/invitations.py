from fastapi import APIRouter, Depends, Query, Request
from pydantic import EmailStr, Field, SecretStr, field_validator

from app.api.auth import current_user, ip, service, sql_id
from app.api.auth_models import Id, Input
from app.api.admin_models import Role
from app.core.errors import ErrorResponse
from app.services.invitations import AccountChallenges, InvitationService

router=APIRouter(prefix='/api/v1',tags=['invitaciones y correo'],
                 responses={n:{'model':ErrorResponse} for n in (400,401,403,404,409,422,429,503)})


class EmailInput(Input):
    email: EmailStr=Field(max_length=254)
    @field_validator('email')
    @classmethod
    def normalize(cls,value): return str(value).lower()


class InviteInput(Input):
    email_destino: EmailStr=Field(max_length=254)
    rol: Role
    @field_validator('email_destino')
    @classmethod
    def normalize(cls,value): return str(value).lower()


class TokenInput(Input):
    token: SecretStr=Field(min_length=32,max_length=512)


class RecoveryInput(TokenInput):
    password_nueva: SecretStr=Field(min_length=12,max_length=128)


def invitations(request): return InvitationService(service(request),request.app.state.mailer)
def challenges(request): return AccountChallenges(service(request),request.app.state.mailer)


@router.post('/organizaciones/{organizacion_id}/invitaciones',status_code=201)
def invite(organizacion_id:Id,body:InviteInput,request:Request,user=Depends(current_user)):
    service(request).throttle('invitar-usuario',str(user['id']),20)
    return invitations(request).invite(user,sql_id(organizacion_id),body)


@router.get('/organizaciones/{organizacion_id}/invitaciones')
def listing(organizacion_id:Id,request:Request,user=Depends(current_user),limite:int=Query(50,ge=1,le=100),cursor:str|None=Query(None,max_length=512)):
    return invitations(request).list_invites(user,sql_id(organizacion_id),limite,cursor)


@router.delete('/organizaciones/{organizacion_id}/invitaciones/{invitacion_id}',status_code=204)
def revoke(organizacion_id:Id,invitacion_id:Id,request:Request,user=Depends(current_user)):
    invitations(request).revoke(user,sql_id(organizacion_id),sql_id(invitacion_id))


@router.post('/invitaciones/aceptar')
def accept(body:TokenInput,request:Request,user=Depends(current_user)):
    return invitations(request).accept(user,body.token.get_secret_value())


@router.post('/auth/solicitar-verificacion',status_code=202)
def request_verification(body:EmailInput,request:Request):
    challenges(request).request(str(body.email),'verificar_email',ip(request))


@router.post('/auth/solicitar-recuperacion',status_code=202)
def request_recovery(body:EmailInput,request:Request):
    challenges(request).request(str(body.email),'recuperar_password',ip(request))


@router.post('/auth/verificar-email',status_code=204)
def verify_email(body:TokenInput,request:Request):
    service(request).throttle('desafio-ip',ip(request),50)
    challenges(request).consume(body.token.get_secret_value(),'verificar_email')


@router.post('/auth/recuperar',status_code=204)
def recover(body:RecoveryInput,request:Request):
    service(request).throttle('desafio-ip',ip(request),50)
    challenges(request).consume(body.token.get_secret_value(),'recuperar_password',body.password_nueva.get_secret_value())
