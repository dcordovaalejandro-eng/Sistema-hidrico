"""Carga datos de demostración en la base local (PGlite).

Crea un usuario, una organización, una instalación con 5 sensores simulados y
10 días de lecturas horarias etiquetadas como origen 'simulado'. Es idempotente:
si el usuario ya existe, no hace nada. Ejecutar con la base local encendida.
"""
import json
import math
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
DSN = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@127.0.0.1:55432/postgres?sslmode=disable')
SECRET = os.environ.get('JWT_SECRET', 'local-presentacion-solo-en-esta-laptop-0123456789')
# app.main crea una app al importarse: forzar configuración local sobre backend/.env.
os.environ.update(APP_ENV='development', DATABASE_URL=DSN, JWT_SECRET=SECRET,
                  EXPECTED_SCHEMA_VERSION='009', DB_POOL_SIZE='1',
                  DB_DISABLE_PREPARED='true')

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.core.security import password_hasher  # noqa: E402
from app.main import create_app  # noqa: E402

# Login local: usuario 'admin' (LOGIN_ALIAS_DOMAIN=example.com) y contraseña 'admin'.
EMAIL = 'admin@example.com'
PASSWORD = 'admin'
# Dispositivo del prototipo virtual (local/prototipo_virtual.py usa los mismos valores).
DEVICE_UID = 'YAKU-VIRTUAL-001'
DEVICE_CREDENTIAL = 'local-prototipo-virtual-solo-en-esta-laptop'
HOURS = 240
CALIBRATION = {
    'caudal': ('caudal_lmin', 0, 100), 'nivel': ('nivel_cm', 0, 100),
    'presion': ('presion_kpa', 0, 1000), 'ph': ('ph', 0, 14),
    'turbidez': ('turbidez_ntu', 0, 1000),
    # Totalizador del caudalímetro (litros acumulados): el servidor deriva de él
    # el consumo horario de las horas que transmite el prototipo virtual.
    'totalizador': ('contador_l', 0, 1_000_000_000),
}
TOTALIZER = 'totalizador'


def main():
    config = Settings(_env_file=None, app_env='development', database_dsn=DSN,
                      jwt_secret=SECRET, auth_attempts=100, db_pool_size=1, db_pool_timeout=30,
                      db_disable_prepared=True)
    with TestClient(create_app(config)) as client:
        engine = client.app.state.auth.repository.engine
        with engine.connect() as c:
            if c.execute(text('SELECT 1 FROM usuarios WHERE email=:e'), {'e': EMAIL}).first():
                print('Los datos de demostración ya existen; no se modificó nada.')
                return

        # La política exige 8+ caracteres al registrarse; se registra con una clave
        # temporal y luego se fija 'admin' directamente (solo base local).
        r = client.post('/api/v1/auth/registro', json={
            'nombre': 'Administrador', 'email': EMAIL, 'password': uuid4().hex})
        assert r.status_code == 201, r.text
        user = int(r.json()['id'])
        with engine.begin() as c:
            c.execute(text('UPDATE usuarios SET password_hash=:h WHERE id=:u'),
                      {'h': password_hasher.hash(PASSWORD), 'u': user})

        uid = DEVICE_UID
        credential = DEVICE_CREDENTIAL
        with engine.begin() as c:
            q = lambda sql, **p: c.execute(text(sql), p)
            c.execute(text("UPDATE usuarios SET email_verificado_en=now() WHERE id=:u"), {'u': user}) \
                if _has_column(c, 'usuarios', 'email_verificado_en') else None
            sector = q("SELECT id FROM sectores WHERE codigo='edificio'").scalar_one()
            org = q("INSERT INTO organizaciones(nombre,tipo) VALUES('Yaku Demo','empresa') RETURNING id").scalar_one()
            q("""INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
                 SELECT :u,:o,id FROM roles WHERE codigo='administrador'""", u=user, o=org)
            inst = q("""INSERT INTO instalaciones(organizacion_id,sector_id,nombre)
                        VALUES(:o,:s,'Edificio Central') RETURNING id""", o=org, s=sector).scalar_one()
            res = q("""INSERT INTO reservorios(instalacion_id,nombre,capacidad_l,altura_util_cm,geometria_json)
                       VALUES(:i,'Tanque elevado',5000,100,CAST(:g AS jsonb)) RETURNING id""",
                    i=inst, g='{"schema_version":1,"tipo":"seccion_constante"}').scalar_one()
            point = q("""INSERT INTO puntos_medicion(instalacion_id,reservorio_id,nombre,funcion)
                         VALUES(:i,:r,'Salida del tanque','nivel') RETURNING id""", i=inst, r=res).scalar_one()
            q("""INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware)
                 VALUES(:uid,'simulado',:cred,'virtual-1.0')""", uid=uid, cred=credential)
            device = q("""INSERT INTO dispositivos_iot(instalacion_id,uid,credencial_ref,firmware,origen)
                          VALUES(:i,:uid,:cred,'virtual-1.0','simulado') RETURNING id""",
                       i=inst, uid=uid, cred=credential).scalar_one()
            for channel, (magnitude, lo, hi) in CALIBRATION.items():
                kind = 'caudal' if channel == TOTALIZER else channel
                sensor = q("""INSERT INTO sensores(instalacion_id,dispositivo_id,punto_id,canal,tipo)
                              VALUES(:i,:d,:p,:ch,:t) RETURNING id""", i=inst, d=device, p=point, ch=channel, t=kind).scalar_one()
                q("""INSERT INTO calibraciones_sensor(sensor_id,version,vigente_desde,parametros_json)
                     VALUES(:s,1,'2026-01-01T00:00:00Z',CAST(:p AS jsonb))""", s=sensor,
                  p=json.dumps({'schema_version': 1, 'magnitud': magnitude, 'minimo': lo, 'maximo': hi}))
            q("""INSERT INTO configuraciones(instalacion_id,version,vigente_desde,parametros_json,creado_por)
                 VALUES(:i,1,'2026-01-01T00:00:00Z',CAST(:p AS jsonb),:u)""", i=inst, u=user,
              p=json.dumps({'schema_version': 1, 'cadencia_s': 3600, 'desconexion_s': 7200, 'reglas': [],
                            'analytics': {'nivel_min_cm': 62, 'presion_min_kpa': 240,
                                          'ph_min': 6.5, 'ph_max': 8.5, 'turbidez_max_ntu': 5}}))

        rng = random.Random(20260925)
        end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        boot = str(uuid4())
        consumption = []
        for i in range(HOURS):
            stamp = end - timedelta(hours=HOURS - i)
            daily = math.sin(2 * math.pi * (((stamp - timedelta(hours=5)).hour) - 7) / 24)
            drop = max(0, i - (HOURS - 24))  # últimas 24 h: descenso de nivel y presión
            values = {
                'caudal': ('caudal_lmin', max(0, 17 + 2 * daily + rng.gauss(0, .3))),
                'nivel': ('nivel_cm', max(0, 84 - drop * 1.05 + rng.gauss(0, .35))),
                'presion': ('presion_kpa', max(0, 283 - drop * 2.15 + rng.gauss(0, 1.1))),
                'ph': ('ph', min(14, max(0, 7.1 + rng.gauss(0, .04)))),
                'turbidez': ('turbidez_ntu', max(0, 1.1 + rng.gauss(0, .07))),
            }
            body = {'schema_version': 1, 'uid': uid, 'boot_id': boot, 'secuencia': str(i),
                    'tipo': 'telemetria', 'capturado_en': stamp.isoformat().replace('+00:00', 'Z'),
                    'reloj_valido': True, 'origen': 'simulado',
                    'lecturas': [{'canal': ch, 'magnitud': m, 'valor': round(v, 3), 'calidad': 'valida'}
                                 for ch, (m, v) in values.items()]}
            r = client.post('/api/v1/iot/mensajes', json=body, headers={'Authorization': f'Bearer {credential}'})
            assert r.status_code == 201, r.text
            litres = max(1, 42 + 13 * daily + (31 if i >= HOURS - 3 else 0) + rng.gauss(0, 1.3))
            consumption.append({'p': point, 'a': stamp.replace(tzinfo=None),
                                'b': (stamp + timedelta(hours=1)).replace(tzinfo=None), 'v': round(litres, 3)})
            if i % 40 == 0:
                print(f'  lecturas {i}/{HOURS}')
        # Hora en curso: queda disponible al cerrarse (actualizado_en = fin) y
        # cubre el tramo previo al arranque del prototipo, que solo completa las horas siguientes.
        daily = math.sin(2 * math.pi * (((end - timedelta(hours=5)).hour) - 7) / 24)
        consumption.append({'p': point, 'a': end.replace(tzinfo=None),
                            'b': (end + timedelta(hours=1)).replace(tzinfo=None),
                            'v': round(max(1, 42 + 13 * daily + rng.gauss(0, 1.3)), 3)})
        with engine.begin() as c:
            # Cada hora de consumo queda disponible justo al cerrarse (actualizado_en = fin).
            # Se fija en el INSERT: un trigger reescribe actualizado_en=now() en cada UPDATE,
            # y con cualquier retraso el pronóstico (que nunca usa datos futuros) descarta todo.
            c.execute(text("""INSERT INTO consumo_historico(punto_id,inicio_utc,fin_utc,granularidad,volumen_l,
                cobertura,calidad,metodo,version_calculo,origen,actualizado_en)
                VALUES(:p,:a,:b,'hora',:v,1,'completo','agregacion','demo-1','simulado',:b)"""), consumption)
            # Simular llegada en vivo: la analítica solo usa lo disponible en cada momento.
            c.execute(text("""UPDATE mensajes_iot SET recibido_en=capturado_en + INTERVAL '5 seconds'
                WHERE dispositivo_id=:d"""), {'d': device})

        login = client.post('/api/v1/auth/android/login', json={'email': EMAIL, 'password': PASSWORD})
        assert login.status_code == 200, login.text
        headers = {'Authorization': f"Bearer {login.json()['access_token']}"}
        run = client.post('/api/v1/analytics/runs', headers=headers,
                          params={'instalacion_id': inst, 'origen': 'simulado', 'horizonte': 24})
        print('Analítica:', run.status_code, (run.text[:200] if run.status_code >= 400 else 'ok'))
        print('Listo. Ingreso: admin / admin')


def _has_column(c, table, column):
    return c.execute(text("""SELECT 1 FROM information_schema.columns
        WHERE table_name=:t AND column_name=:c"""), {'t': table, 'c': column}).first() is not None


if __name__ == '__main__':
    main()
