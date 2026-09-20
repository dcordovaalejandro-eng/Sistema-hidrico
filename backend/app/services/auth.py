import secrets
from datetime import timedelta, timezone
from uuid import uuid4

import jwt

from app.core.errors import ServiceError
from app.core.security import (DUMMY_HASH, decode_access, invalid_session, now_utc,
                               password_hasher, secret_digest, token_hash, verify_password)
from app.repositories.auth import audit, one, run


def public_user(row):
    return {'id': str(row['id']), 'nombre': row['nombre'], 'email': row['email'],
            'email_verificado': row['email_verificado_en'] is not None, 'activo': bool(row['activo'])}


class AuthService:
    def __init__(self, repository, settings):
        self.repository = repository
        self.settings = settings

    def configured(self):
        if not self.settings.jwt_secret.get_secret_value():
            raise ServiceError(503, 'AUTH_NO_CONFIGURADA', 'Autenticación no configurada.')

    def throttle(self, scope, identity, limit=None):
        self.configured()
        now = now_utc()
        key = secret_digest(self.settings.jwt_secret.get_secret_value(), scope, identity)
        blocked = False
        with self.repository.transaction() as c:
            # Inserción concurrente y bloqueo de la misma clave serializan el contador.
            run(c, '''INSERT INTO limites_intentos(clave_hash,ventana_inicio,intentos,expira_en)
                VALUES(:key,:now,0,:expiry) ON DUPLICATE KEY UPDATE clave_hash=clave_hash''',
                key=key, now=now, expiry=now + timedelta(seconds=self.settings.auth_window_seconds))
            row = one(c, 'SELECT * FROM limites_intentos WHERE clave_hash=:key FOR UPDATE', key=key)
            if row['expira_en'] <= now:
                run(c, '''UPDATE limites_intentos SET ventana_inicio=:now,intentos=1,
                    bloqueado_hasta=NULL,expira_en=:expiry WHERE clave_hash=:key''',
                    now=now, expiry=now + timedelta(seconds=self.settings.auth_window_seconds), key=key)
            elif row['intentos'] >= (limit or self.settings.auth_attempts):
                run(c, 'UPDATE limites_intentos SET bloqueado_hasta=expira_en WHERE clave_hash=:key', key=key)
                blocked = True
            else:
                run(c, 'UPDATE limites_intentos SET intentos=intentos+1 WHERE clave_hash=:key', key=key)
        if blocked:
            raise ServiceError(429, 'DEMASIADOS_INTENTOS', 'Espere antes de volver a intentarlo.')

    def register(self, body, ip):
        self.throttle('registro-ip', ip, 20)
        encoded = password_hasher.hash(body.password.get_secret_value())
        with self.repository.transaction() as c:
            result = run(c, 'INSERT INTO usuarios(nombre,email,password_hash) VALUES(:name,:email,:password)',
                         name=body.nombre, email=str(body.email), password=encoded)
            uid = result.lastrowid
            audit(c, uid, 'registro', 'usuarios', uid)
            return public_user(one(c, 'SELECT * FROM usuarios WHERE id=:id', id=uid))

    def _issue(self, c, user, session):
        now = now_utc()
        expires = min(now + timedelta(seconds=self.settings.access_token_seconds), session['expira_en'])
        claims = {'sub': str(user['id']), 'sid': session['id'],
                  'iss': self.settings.jwt_issuer, 'aud': self.settings.jwt_audience,
                  'iat': now.replace(tzinfo=timezone.utc), 'nbf': now.replace(tzinfo=timezone.utc),
                  'exp': expires.replace(tzinfo=timezone.utc)}
        access = jwt.encode(claims, self.settings.jwt_secret.get_secret_value(), algorithm='HS256')
        refresh = secrets.token_urlsafe(48)
        run(c, '''INSERT INTO renovaciones_sesion(sesion_id,token_hash,emitida_en,expira_en)
            VALUES(:sid,:hash,:now,:expiry)''', sid=session['id'], hash=token_hash(refresh),
            now=now, expiry=session['expira_en'])
        return {'access_token': access, 'token_type': 'Bearer',
                'expires_in': max(1, int((expires-now).total_seconds())),
                'usuario': public_user(user), 'refresh_token': refresh,
                '_sid': session['id'], '_expiry': session['expira_en']}

    def login(self, body, client, ip):
        self.throttle('login-ip', ip, 50)
        self.throttle('login-email', str(body.email))
        with self.repository.transaction() as c:
            user = one(c, 'SELECT * FROM usuarios WHERE email=:email FOR UPDATE', email=str(body.email))
            ok = verify_password(user['password_hash'] if user else DUMMY_HASH, body.password.get_secret_value())
            if not user or not ok or not user['activo']:
                raise invalid_session()
            if password_hasher.check_needs_rehash(user['password_hash']):
                run(c, 'UPDATE usuarios SET password_hash=:hash WHERE id=:id',
                    hash=password_hasher.hash(body.password.get_secret_value()), id=user['id'])
            now = now_utc()
            session = {'id': str(uuid4()), 'expira_en': now + timedelta(days=self.settings.session_days)}
            run(c, '''INSERT INTO sesiones_usuario(id,usuario_id,cliente,creada_en,expira_en)
                VALUES(:sid,:user,:client,:now,:expiry)''', sid=session['id'], user=user['id'],
                client=client, now=now, expiry=session['expira_en'])
            audit(c, user['id'], 'login', 'sesiones_usuario', session['id'])
            return self._issue(c, user, session)

    def csrf(self, sid):
        return secret_digest(self.settings.jwt_secret.get_secret_value(), 'csrf', sid).hex()

    def refresh(self, token, client, ip, csrf=None):
        self.throttle('refresh-ip', ip, 100)
        failure = None
        result = None
        with self.repository.transaction() as c:
            lookup = one(c, '''SELECT r.sesion_id,s.usuario_id FROM renovaciones_sesion r
                JOIN sesiones_usuario s ON s.id=r.sesion_id WHERE r.token_hash=:hash''', hash=token_hash(token))
            if not lookup:
                raise invalid_session()
            # Orden de locks común: usuario, sesión, renovación. Cambio de password usa el mismo orden.
            user = one(c, 'SELECT * FROM usuarios WHERE id=:id FOR UPDATE', id=lookup['usuario_id'])
            session = one(c, 'SELECT * FROM sesiones_usuario WHERE id=:id FOR UPDATE', id=lookup['sesion_id'])
            renewal = one(c, 'SELECT * FROM renovaciones_sesion WHERE token_hash=:hash FOR UPDATE', hash=token_hash(token))
            now = now_utc()
            if (not user['activo'] or session['revocada_en'] or session['expira_en'] <= now
                    or renewal['expira_en'] <= now or session['cliente'] != client):
                raise invalid_session()
            if client == 'web' and (not csrf or not secrets.compare_digest(csrf.encode(), self.csrf(session['id']).encode())):
                raise ServiceError(403, 'CSRF_INVALIDO', 'Verificación de origen inválida.')
            if renewal['consumida_en']:
                run(c, 'UPDATE sesiones_usuario SET revocada_en=:now WHERE id=:id', now=now, id=session['id'])
                audit(c, user['id'], 'reutilizacion_refresh', 'sesiones_usuario', session['id'])
                failure = invalid_session()
            else:
                run(c, 'UPDATE renovaciones_sesion SET consumida_en=:now WHERE id=:id', now=now, id=renewal['id'])
                result = self._issue(c, user, session)
        # Revocación por reutilización ya confirmada: no deshacerla al lanzar error.
        if failure:
            raise failure
        return result

    def authenticate(self, token):
        self.configured()
        claims = decode_access(token, self.settings)
        with self.repository.transaction() as c:
            row = one(c, '''SELECT u.*,s.id AS sid,s.cliente FROM usuarios u
                JOIN sesiones_usuario s ON s.usuario_id=u.id
                WHERE u.id=:uid AND s.id=:sid AND u.activo=TRUE
                  AND s.revocada_en IS NULL AND s.expira_en>:now''',
                uid=int(claims['sub']), sid=claims['sid'], now=now_utc())
            if not row:
                raise invalid_session()
            return dict(row)

    def logout(self, user):
        with self.repository.transaction() as c:
            one(c, 'SELECT id FROM usuarios WHERE id=:id FOR UPDATE', id=user['id'])
            run(c, 'UPDATE sesiones_usuario SET revocada_en=COALESCE(revocada_en,:now) WHERE id=:sid AND usuario_id=:uid',
                now=now_utc(), sid=user['sid'], uid=user['id'])
            audit(c, user['id'], 'logout', 'sesiones_usuario', user['sid'])

    def profile_update(self, user, name):
        with self.repository.transaction() as c:
            self._locked_user(c, user)
            run(c, 'UPDATE usuarios SET nombre=:name WHERE id=:id', name=name, id=user['id'])
            audit(c, user['id'], 'perfil_actualizado', 'usuarios', user['id'])
            return public_user(one(c, 'SELECT * FROM usuarios WHERE id=:id', id=user['id']))

    def _locked_user(self, c, user):
        current = one(c, 'SELECT * FROM usuarios WHERE id=:id FOR UPDATE', id=user['id'])
        session = one(c, '''SELECT id FROM sesiones_usuario WHERE id=:sid AND usuario_id=:uid
            AND revocada_en IS NULL AND expira_en>:now FOR UPDATE''',
            sid=user['sid'], uid=user['id'], now=now_utc())
        if not current or not current['activo'] or not session:
            raise invalid_session()
        return current

    def password_change(self, user, body, ip):
        self.throttle('password-user', str(user['id']))
        self.throttle('password-ip', ip, 50)
        with self.repository.transaction() as c:
            current = self._locked_user(c, user)
            if not verify_password(current['password_hash'], body.password_actual.get_secret_value()):
                raise invalid_session()
            run(c, 'UPDATE usuarios SET password_hash=:hash WHERE id=:id',
                hash=password_hasher.hash(body.password_nueva.get_secret_value()), id=user['id'])
            run(c, 'UPDATE sesiones_usuario SET revocada_en=COALESCE(revocada_en,:now) WHERE usuario_id=:id',
                now=now_utc(), id=user['id'])
            audit(c, user['id'], 'password_actualizada', 'usuarios', user['id'])
