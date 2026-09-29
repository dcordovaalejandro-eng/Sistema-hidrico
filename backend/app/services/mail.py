import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlsplit

from app.core.errors import ServiceError


class SmtpMailer:
    """Transporte SSL explícito. No hay modo de imprimir tokens ni destinatarios en logs."""
    def __init__(self,settings):
        self.settings=settings

    def ensure(self):
        s=self.settings
        url=urlsplit(s.public_web_url)
        if (not s.smtp_host or not s.smtp_from or url.scheme!='https' or not url.netloc
                or url.query or url.fragment or url.username or url.password):
            raise ServiceError(503,'CORREO_NO_CONFIGURADO','Correo no configurado.')

    def send(self,email,purpose,token):
        self.ensure(); s=self.settings
        routes={'verificar_email':'verificar-email','recuperar_password':'restablecer-password','invitacion':'web/invitacion'}
        route=routes.get(purpose)
        if route is None:
            raise ServiceError(500,'CORREO_PROPOSITO_INVALIDO','Tipo de enlace no disponible.')
        message=EmailMessage()
        message['From']=s.smtp_from; message['To']=email
        message['Subject']='Sistema Hidrico: '+purpose
        message.set_content('Completa la operacion en tu aplicacion. Enlace de un solo uso:\n'
                            +s.public_web_url.rstrip('/')+'/'+route+'#token='+token)
        try:
            with smtplib.SMTP_SSL(s.smtp_host,s.smtp_port,context=ssl.create_default_context(),timeout=10) as smtp:
                if s.smtp_user:
                    smtp.login(s.smtp_user,s.smtp_password.get_secret_value())
                smtp.send_message(message)
        except (smtplib.SMTPException,OSError):
            raise ServiceError(503,'CORREO_NO_DISPONIBLE','No se pudo entregar el mensaje al servidor de correo.') from None
