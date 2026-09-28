import secrets
from datetime import timedelta

from app.core.errors import ServiceError
from app.core.security import now_utc, token_hash, password_hasher
from app.repositories.auth import audit, one, run
from app.services.admin import AdminService


def public_invitation(row):
    state='aceptada' if row['aceptada_en'] else 'revocada' if row['revocada_en'] else 'expirada' if row['expira_en']<=now_utc() else 'pendiente'
    return {'id':str(row['id']),'email_destino':row['email_destino'],'rol':row['rol'],
            'expira_en':row['expira_en'].isoformat(timespec='milliseconds')+'Z','estado':state}


class InvitationService(AdminService):
    def __init__(self,auth,mailer):
        super().__init__(auth); self.mailer=mailer

    def invite(self,user,org,body):
        self.mailer.ensure()
        token=secrets.token_urlsafe(48); now=now_utc()
        with self.scope(user,org,write=True) as c:
            if not user['email_verificado_en']:
                raise ServiceError(403,'EMAIL_NO_VERIFICADO','Verifica tu correo antes de invitar.')
            run(c,'''UPDATE invitaciones_organizacion SET revocada_en=:now WHERE organizacion_id=:org
                AND email_destino=:email AND aceptada_en IS NULL AND revocada_en IS NULL''',now=now,org=org,email=body.email_destino)
            rid=one(c,'''INSERT INTO invitaciones_organizacion(organizacion_id,rol_id,invitado_por,email_destino,token_hash,creada_en,expira_en)
                SELECT :org,id,:user,:email,:hash,:now,:expiry FROM roles WHERE codigo=:role RETURNING id''',org=org,user=user['id'],
                email=body.email_destino,hash=token_hash(token),now=now,expiry=now+timedelta(days=7),role=body.rol)['id']
            audit(c,user['id'],'invitacion_creada','invitaciones_organizacion',rid,org)
            row=one(c,'''SELECT i.*,r.codigo AS rol FROM invitaciones_organizacion i JOIN roles r ON r.id=i.rol_id WHERE i.id=:id''',id=rid)
        try:
            self.mailer.send(body.email_destino,'invitacion',token)
        except ServiceError:
            with self.auth.repository.transaction() as c:
                run(c,'UPDATE invitaciones_organizacion SET revocada_en=:now WHERE id=:id AND aceptada_en IS NULL',now=now_utc(),id=rid)
            raise
        return public_invitation(row)

    def list_invites(self,user,org,limit,cursor):
        scope=f"invites:{user['id']}:{org}"; last=self._cursor(scope,encoded=cursor)
        with self.scope(user,org,write=True) as c:
            rows=run(c,'''SELECT i.*,r.codigo AS rol FROM invitaciones_organizacion i JOIN roles r ON r.id=i.rol_id
                WHERE i.organizacion_id=:org AND i.id>:last ORDER BY i.id LIMIT :lim''',org=org,last=last,lim=limit+1).mappings().all()
            return {'datos':[public_invitation(r) for r in rows[:limit]],'siguiente_cursor':self._cursor(scope,rows[limit-1]['id']) if len(rows)>limit else None}

    def revoke(self,user,org,rid):
        with self.scope(user,org,write=True) as c:
            row=one(c,'SELECT * FROM invitaciones_organizacion WHERE id=:id AND organizacion_id=:org FOR UPDATE',id=rid,org=org)
            if not row:
                raise ServiceError(404,'RECURSO_NO_DISPONIBLE','Invitación no disponible.')
            if row['aceptada_en']:
                raise ServiceError(409,'INVITACION_ACEPTADA','Gestiona la membresía ya creada.')
            run(c,'UPDATE invitaciones_organizacion SET revocada_en=COALESCE(revocada_en,:now) WHERE id=:id',now=now_utc(),id=rid)
            audit(c,user['id'],'invitacion_revocada','invitaciones_organizacion',rid,org)

    def accept(self,user,token):
        self.auth.throttle('aceptar-invitacion',str(user['id']))
        error=ServiceError(409,'INVITACION_NO_DISPONIBLE','Invitación no disponible.')
        with self.auth.repository.transaction() as c:
            current=self.auth._locked_user(c,user)
            lookup=one(c,'SELECT organizacion_id FROM invitaciones_organizacion WHERE token_hash=:hash',hash=token_hash(token))
            if not lookup: raise error
            org=lookup['organizacion_id']
            organization=one(c,'SELECT * FROM organizaciones WHERE id=:id FOR UPDATE',id=org)
            row=one(c,'SELECT * FROM invitaciones_organizacion WHERE token_hash=:hash FOR UPDATE',hash=token_hash(token))
            now=now_utc()
            if (not organization['activo'] or row['aceptada_en'] or row['revocada_en'] or row['expira_en']<=now
                    or row['email_destino']!=current['email'] or not current['email_verificado_en']):
                raise error
            # FOR UPDATE: lectura actual tras esperar lock de organización, no snapshot anterior.
            issuer=one(c,'''SELECT m.usuario_id FROM membresias m JOIN roles r ON r.id=m.rol_id JOIN usuarios u ON u.id=m.usuario_id
                WHERE m.organizacion_id=:org AND m.usuario_id=:issuer AND m.activo=TRUE AND u.activo=TRUE AND r.codigo='administrador' FOR UPDATE''',org=org,issuer=row['invitado_por'])
            if not issuer: raise error
            existing=one(c,'SELECT * FROM membresias WHERE organizacion_id=:org AND usuario_id=:uid FOR UPDATE',org=org,uid=user['id'])
            if existing and existing['activo']:
                role_id=existing['rol_id']
            else:
                role_id=row['rol_id']
                run(c,'''INSERT INTO membresias(usuario_id,organizacion_id,rol_id) VALUES(:uid,:org,:role)
                    ON CONFLICT (usuario_id,organizacion_id)
                    DO UPDATE SET rol_id=EXCLUDED.rol_id,activo=TRUE''',uid=user['id'],org=org,role=role_id)
            run(c,'UPDATE invitaciones_organizacion SET aceptada_en=:now,aceptada_por=:uid WHERE id=:id',now=now,uid=user['id'],id=row['id'])
            audit(c,user['id'],'invitacion_aceptada','invitaciones_organizacion',row['id'],org)
            role=one(c,'SELECT codigo FROM roles WHERE id=:id',id=role_id)['codigo']
            return {'id':str(org),'nombre':organization['nombre'],'tipo':organization['tipo'],'activo':True,'mi_rol':role}


class AccountChallenges:
    def __init__(self,auth,mailer): self.auth=auth; self.mailer=mailer

    def request(self,email,purpose,ip):
        self.mailer.ensure()
        self.auth.throttle('correo-ip',ip,20)
        self.auth.throttle('correo-email',email)
        token=secrets.token_urlsafe(48); rid=None
        with self.auth.repository.transaction() as c:
            user=one(c,'SELECT * FROM usuarios WHERE email=:email AND activo=TRUE FOR UPDATE',email=email)
            if user:
                now=now_utc()
                run(c,'''UPDATE desafios_cuenta SET revocado_en=:now WHERE usuario_id=:uid AND proposito=:purpose
                    AND consumido_en IS NULL AND revocado_en IS NULL''',now=now,uid=user['id'],purpose=purpose)
                rid=one(c,'''INSERT INTO desafios_cuenta(usuario_id,proposito,email_destino,token_hash,creado_en,expira_en)
                    VALUES(:uid,:purpose,:email,:hash,:now,:expiry) RETURNING id''',uid=user['id'],purpose=purpose,email=email,
                    hash=token_hash(token),now=now,expiry=now+timedelta(minutes=30))['id']
        if rid:
            try: self.mailer.send(email,purpose,token)
            except ServiceError:
                with self.auth.repository.transaction() as c:
                    run(c,'UPDATE desafios_cuenta SET revocado_en=:now WHERE id=:id AND consumido_en IS NULL',now=now_utc(),id=rid)
                # Respuesta genérica también en fallo de entrega para no revelar si existe cuenta.

    def consume(self,token,purpose,password=None):
        self.auth.throttle('consumir-desafio',token_hash(token).hex(),10)
        error=ServiceError(409,'TOKEN_NO_DISPONIBLE','Token no disponible.')
        with self.auth.repository.transaction() as c:
            lookup=one(c,'SELECT usuario_id FROM desafios_cuenta WHERE token_hash=:hash',hash=token_hash(token))
            if not lookup: raise error
            user=one(c,'SELECT * FROM usuarios WHERE id=:id FOR UPDATE',id=lookup['usuario_id'])
            row=one(c,'SELECT * FROM desafios_cuenta WHERE token_hash=:hash FOR UPDATE',hash=token_hash(token))
            now=now_utc()
            if (not user['activo'] or row['email_destino']!=user['email'] or row['proposito']!=purpose
                    or row['consumido_en'] or row['revocado_en'] or row['expira_en']<=now): raise error
            if purpose=='verificar_email':
                run(c,'UPDATE usuarios SET email_verificado_en=:now WHERE id=:id',now=now,id=user['id'])
            else:
                run(c,'UPDATE usuarios SET password_hash=:hash WHERE id=:id',hash=password_hasher.hash(password),id=user['id'])
                run(c,'UPDATE sesiones_usuario SET revocada_en=COALESCE(revocada_en,:now) WHERE usuario_id=:id',now=now,id=user['id'])
            run(c,'UPDATE desafios_cuenta SET consumido_en=:now WHERE id=:id',now=now,id=row['id'])
            audit(c,user['id'],purpose,'usuarios',user['id'])
