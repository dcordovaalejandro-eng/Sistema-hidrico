import base64
import hashlib
import hmac
import json

from app.core.errors import ServiceError
from app.repositories.auth import one, run


class AccessService:
    def __init__(self, auth):
        self.auth = auth

    def member(self, c, user, org, roles=None):
        row = one(c, '''SELECT r.codigo FROM membresias m JOIN organizaciones o ON o.id=m.organizacion_id
            JOIN roles r ON r.id=m.rol_id WHERE m.usuario_id=:uid AND m.organizacion_id=:org
            AND m.activo=TRUE AND o.activo=TRUE''', uid=user['id'], org=org)
        if not row:
            raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Recurso no disponible.')
        if roles and row['codigo'] not in roles:
            raise ServiceError(403, 'PERMISO_DENEGADO', 'Permiso insuficiente.')
        return row['codigo']

    def _cursor(self, scope, last=None, encoded=None):
        key = self.auth.settings.jwt_secret.get_secret_value().encode()
        if encoded:
            try:
                data, signature = encoded.split('.')
                expected = hmac.new(key, data.encode(), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, signature):
                    raise ValueError()
                body = json.loads(base64.urlsafe_b64decode(data.encode()))
                if body['scope'] != scope or not isinstance(body['last'], int) or body['last'] < 1:
                    raise ValueError()
                return body['last']
            except (ValueError, KeyError, TypeError):
                raise ServiceError(422, 'CURSOR_INVALIDO', 'Cursor no válido para esta consulta.') from None
        if last is None:
            return 0
        data = base64.urlsafe_b64encode(json.dumps({'scope': scope, 'last': last}).encode()).decode()
        return data + '.' + hmac.new(key, data.encode(), hashlib.sha256).hexdigest()

    def organizations(self, user, limit, cursor):
        scope = f"orgs:{user['id']}"
        last = self._cursor(scope, encoded=cursor)
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c, user)
            rows = run(c, '''SELECT o.id,o.nombre,o.tipo,o.activo,r.codigo AS mi_rol
                FROM organizaciones o JOIN membresias m ON m.organizacion_id=o.id
                JOIN roles r ON r.id=m.rol_id WHERE m.usuario_id=:uid AND m.activo=TRUE
                AND o.activo=TRUE AND o.id>:last ORDER BY o.id LIMIT :lim''',
                uid=user['id'], last=last, lim=limit+1).mappings().all()
            data = [dict(r, id=str(r['id']), activo=bool(r['activo'])) for r in rows[:limit]]
            return {'datos': data, 'siguiente_cursor': self._cursor(scope, rows[limit-1]['id']) if len(rows)>limit else None}

    def members(self, user, org, limit, cursor):
        scope = f"members:{user['id']}:{org}"
        last = self._cursor(scope, encoded=cursor)
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c, user)
            self.member(c, user, org, ['administrador'])
            rows = run(c, '''SELECT m.usuario_id,u.nombre,r.codigo AS rol,m.activo FROM membresias m
                JOIN usuarios u ON u.id=m.usuario_id JOIN roles r ON r.id=m.rol_id
                WHERE m.organizacion_id=:org AND m.usuario_id>:last ORDER BY m.usuario_id LIMIT :lim''',
                org=org,last=last,lim=limit+1).mappings().all()
            return {'datos': [dict(r,usuario_id=str(r['usuario_id']),activo=bool(r['activo'])) for r in rows[:limit]],
                    'siguiente_cursor': self._cursor(scope,rows[limit-1]['usuario_id']) if len(rows)>limit else None}

    def installation(self, user, org, installation):
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c, user)
            self.member(c, user, org)
            row = one(c, '''SELECT id,organizacion_id,nombre,sector_id,zona_horaria,activo
                FROM instalaciones WHERE id=:id AND organizacion_id=:org AND activo=TRUE''', id=installation, org=org)
            if not row:
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Recurso no disponible.')
            return dict(row, id=str(row['id']), organizacion_id=str(row['organizacion_id']),
                        sector_id=str(row['sector_id']), activo=bool(row['activo']))
