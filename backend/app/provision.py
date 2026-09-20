"""Herramienta técnica local. No es un endpoint de clientes."""
import argparse
import re
import secrets
from datetime import timedelta

from app.core.config import Settings
from app.core.security import now_utc, token_hash
from app.repositories.database import create_database_engine
from app.repositories.auth import AuthRepository, one, run
from app.core.errors import ServiceError


def provision(repository,uid,origin,credential,firmware):
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._:-]{0,79}',uid) or origin not in ('real','simulado'):
        raise ValueError('Serial u origen inválido.')
    if not 1<=len(credential)<=255 or not 1<=len(firmware)<=40:
        raise ValueError('Referencia o firmware inválido.')
    token=secrets.token_urlsafe(48); now=now_utc()
    with repository.transaction() as c:
        equipment=one(c,'SELECT * FROM equipos_provisionados WHERE uid=:uid FOR UPDATE',uid=uid)
        if equipment:
            raise ServiceError(409,'EQUIPO_EXISTENTE','Equipo ya provisionado; no se reemiten códigos automáticamente.')
        run(c,'INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware) VALUES(:uid,:origin,:credential,:firmware)',uid=uid,origin=origin,credential=credential,firmware=firmware)
        run(c,'''INSERT INTO activaciones_equipo(equipo_uid,token_hash,creada_en,expira_en)
            VALUES(:uid,:hash,:now,:expiry)''',uid=uid,hash=token_hash(token),now=now,expiry=now+timedelta(days=7))
        run(c,'''INSERT INTO auditoria(actor_servicio,accion,entidad,entidad_id,detalle_json)
            VALUES('cli_provision','equipo_provisionado','equipos_provisionados',:uid,JSON_OBJECT('schema_version',1))''',uid=uid)
    return token


def main():
    parser=argparse.ArgumentParser(description='Provisionar equipo nuevo y emitir activación de 7 días.')
    parser.add_argument('--serial',required=True)
    parser.add_argument('--origen',choices=['real','simulado'],required=True)
    parser.add_argument('--credencial-ref',required=True,help='Referencia a secreto protegido; NO el secreto.')
    parser.add_argument('--firmware',required=True)
    args=parser.parse_args()
    engine=create_database_engine(Settings())
    try:
        token=provision(AuthRepository(engine),args.serial,args.origen,args.credencial_ref,args.firmware)
        print('Activación de un solo uso. Entregar por canal privado; no copiar a logs ni Git:')
        print(token)
    finally:
        engine.dispose()


if __name__=='__main__': main()
