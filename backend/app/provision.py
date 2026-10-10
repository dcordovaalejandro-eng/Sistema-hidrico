"""Herramienta técnica local. No es un endpoint de clientes."""
import argparse
import json
import re
import secrets
from datetime import timedelta

from app.core.config import Settings
from app.core.security import now_utc, token_hash
from app.repositories.database import create_database_engine
from app.repositories.auth import AuthRepository, one, run
from app.core.errors import ServiceError
from app.models.prototype import PrototypeModel


def register_model(repository, manifest: PrototypeModel):
    with repository.transaction() as c:
        if one(c, 'SELECT codigo FROM modelos_prototipo WHERE codigo=:code FOR UPDATE', code=manifest.codigo):
            raise ServiceError(409, 'MODELO_EXISTENTE', 'Modelo ya registrado; crear una revisión nueva.')
        run(c, '''INSERT INTO modelos_prototipo
            (codigo,nombre,revision_hardware,protocolo_version,capacidades_json)
            VALUES(:code,:name,:revision,:protocol,CAST(:capabilities AS JSONB))''',
            code=manifest.codigo, name=manifest.nombre, revision=manifest.revision_hardware,
            protocol=manifest.protocolo_version,
            capabilities=manifest.model_dump_json(include={'cadencia_s', 'canales'}))
        run(c, '''INSERT INTO auditoria(actor_servicio,accion,entidad,entidad_id,detalle_json)
            VALUES('cli_provision','modelo_registrado','modelos_prototipo',:code,jsonb_build_object('schema_version',1))''',
            code=manifest.codigo)
    return manifest.codigo


def provision(repository,uid,origin,credential,firmware,model_code):
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._:-]{0,79}',uid) or origin not in ('real','simulado'):
        raise ValueError('Serial u origen inválido.')
    if not 1<=len(credential)<=255 or not 1<=len(firmware)<=40 or not re.fullmatch(r'[A-Z0-9][A-Z0-9._:-]{0,79}',model_code):
        raise ValueError('Referencia o firmware inválido.')
    token=secrets.token_urlsafe(48); now=now_utc()
    with repository.transaction() as c:
        if not one(c, 'SELECT codigo FROM modelos_prototipo WHERE codigo=:code AND activo=TRUE', code=model_code):
            raise ServiceError(422,'MODELO_NO_REGISTRADO','Registre primero un modelo físico activo.')
        equipment=one(c,'SELECT * FROM equipos_provisionados WHERE uid=:uid FOR UPDATE',uid=uid)
        if equipment:
            raise ServiceError(409,'EQUIPO_EXISTENTE','Equipo ya provisionado; no se reemiten códigos automáticamente.')
        run(c,'''INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware,modelo_codigo)
            VALUES(:uid,:origin,:credential,:firmware,:model)''',uid=uid,origin=origin,
            credential=credential,firmware=firmware,model=model_code)
        run(c,'''INSERT INTO activaciones_equipo(equipo_uid,token_hash,creada_en,expira_en)
            VALUES(:uid,:hash,:now,:expiry)''',uid=uid,hash=token_hash(token),now=now,expiry=now+timedelta(days=7))
        run(c,'''INSERT INTO auditoria(actor_servicio,accion,entidad,entidad_id,detalle_json)
            VALUES('cli_provision','equipo_provisionado','equipos_provisionados',:uid,jsonb_build_object('schema_version',1))''',uid=uid)
    return token


def activation_qr_payload(uid, token):
    """Versioned payload consumed by the mobile QR flow; callers must deliver securely."""
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._:-]{0,79}', uid) or not re.fullmatch(r'[A-Za-z0-9_-]{32,512}', token):
        raise ValueError('Identificador o código de activación inválido.')
    return json.dumps({'schema_version': 1, 'uid': uid, 'codigo_activacion': token},
                      separators=(',', ':'), ensure_ascii=True)


def main():
    parser=argparse.ArgumentParser(description='Provisionar equipo nuevo y emitir activación de 7 días.')
    parser.add_argument('--serial',required=True)
    parser.add_argument('--origen',choices=['real','simulado'],required=True)
    parser.add_argument('--credencial-ref',required=True,help='Referencia a secreto protegido; NO el secreto.')
    parser.add_argument('--firmware',required=True)
    parser.add_argument('--modelo',required=True,help='Código de modelo físico registrado previamente')
    args=parser.parse_args()
    engine=create_database_engine(Settings())
    try:
        token=provision(AuthRepository(engine),args.serial,args.origen,args.credencial_ref,args.firmware,args.modelo)
        print('Payload QR de un solo uso. Codificar y entregar por canal privado; no copiar a logs ni Git:')
        print(activation_qr_payload(args.serial, token))
    finally:
        engine.dispose()


if __name__=='__main__': main()
