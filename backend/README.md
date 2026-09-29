# Backend — identidad, administración y analítica

> **Despliegue actual:** PostgreSQL/Supabase mediante `DATABASE_URL` y Psycopg.
> Railway ejecuta el `Dockerfile` de la raíz. Ver
> [Railway + Supabase + Cloudflare](../docs/DESPLIEGUE_RAILWAY_SUPABASE.md).
> Las secciones sobre MySQL documentan las pruebas históricas y no deben usarse
> para configurar el despliegue nuevo.

Analítica baseline implementada en `/api/v1/analytics`: patrones, predicciones 6/12/24 h, ejecución persistida y alertas con ciclo de estados. Ver [guía de analítica](../docs/ANALITICA_IMPLEMENTACION.md). La cuenta de aplicación requiere además SELECT/INSERT/UPDATE en `analytics_ejecuciones`, `alertas_predictivas`, `alertas` y `notificaciones`; sin permisos DDL.

Pruebas analíticas: `python -m pytest tests/test_analytics.py`. Integración: habilitar `HIDRICO_TEST_ANALYTICS=1`, `HIDRICO_TEST_ADMIN_DATABASE=hidrico_h9_analytics_test` y `HIDRICO_TEST_PORT` en una instancia aislada migrada a 006; ejecutar `tests/test_analytics_mysql.py`. Nunca usar la base del piloto.

FastAPI con configuración validada, SQLAlchemy/Psycopg, conexión PostgreSQL en UTC, registro, login web/Android, renovación, logout, perfil, cambio de contraseña y consultas con autorización por organización. Ver [hito 8](../docs/08_AUTENTICACION_AUTORIZACION.md).

Gestión administrativa, vinculación de dispositivos, invitaciones, verificación de correo y recuperación de contraseña implementadas en el [hito 9](../docs/09_GESTION_ADMINISTRATIVA.md). El dashboard web conectado está en `web/`; Android queda fuera de este alcance.

Configurar JWT_SECRET con al menos 32 bytes aleatorios. Si está vacío, autenticación devuelve 503 y los diagnósticos siguen disponibles. Generarlo localmente con Python `secrets.token_urlsafe(48)` y conservarlo en `.env`, nunca en Git. No cambiarlo entre reinicios salvo rotación planificada: cambiarlo invalida firmas JWT, CSRF y cursores.

La cuenta MySQL del backend requiere SELECT sobre tablas consultadas; INSERT/UPDATE en usuarios, sesiones_usuario, renovaciones_sesion, limites_intentos, organizaciones, membresias, instalaciones, reservorios, puntos_medicion, sensores, dispositivos_iot e invitaciones_organizacion; INSERT en calibraciones_sensor, configuraciones y auditoria; INSERT/UPDATE en desafios_cuenta; UPDATE en equipos_provisionados y activaciones_equipo. Verificar los nombres con el esquema antes de conceder permisos. La CLI técnica requiere además INSERT en las dos últimas tablas con una cuenta separada. No necesita DELETE físico, CREATE, ALTER, DROP ni permisos de administrador. Los scripts de migración siguen siendo independientes.

## Ejecutar en Windows

Desde la raíz, con Python 3.12 disponible:

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Si `python` o `py` no funcionan, la instalación encontrada en este equipo está en `C:\Users\deca_\AppData\Local\Programs\Python\Python312\python.exe`. Puede invocarse con `&` y ruta entre comillas.

Crear `backend/.env` a partir de `.env.example` y completar los valores locales. No subirlo a Git. La base Supabase debe instalarse con `database/supabase/001_schema.sql`. Sin PostgreSQL configurado, liveness funciona, pero readiness no informa listo.

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --no-access-log --no-proxy-headers
```

- `http://127.0.0.1:8000/docs`: documentación de rutas realmente implementadas, en desarrollo.
- `GET /health/live`: proceso vivo, sin acceder a MySQL.
- `GET /health/ready`: requiere `X-Diagnostics-Token` con el valor configurado; verifica conexión y secuencia exacta de versiones 001–006.
- `/api/v1/auth/*`: registro, login web/Android, refresh, logout, verificación y recuperación. Las operaciones de envío requieren SMTP configurado.
- `/api/v1/perfil`: consulta y edición del nombre; `/api/v1/perfil/password` cambia contraseña e invalida sesiones.
- Consultas de organizaciones propias, miembros (administrador) e instalación perteneciente a organización autorizada.

`contracts/openapi.json` contiene el contrato completo objetivo. `/openapi.json` generado por FastAPI refleja únicamente la implementación actual. Los endpoints operativos están fuera del prefijo de negocio. Usar login Android para probar Bearer en Swagger. Login web exige Origin permitido y cookies Secure; configurar CORS_ORIGINS con el origen exacto. En piloto web/API deben compartir origen mediante proxy HTTPS. No desactivar Secure para resolver una configuración incorrecta.

## Analítica automática

Ejecutar un proceso separado de los trabajadores HTTP con la misma configuración de base:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\run_analytics.py --interval-seconds 300
```

Sin `--interval-seconds`, hace una sola pasada para que pueda invocarse desde un programador externo. Sólo procesa instalaciones activas con dispositivos `real` no revocados; no analiza el origen simulado. Un bloqueo asesorio PostgreSQL impide pasadas concurrentes, cada instalación se confirma por separado y el resultado imprime cantidades y los IDs de instalaciones fallidas sin exponer SQL ni datos personales. La deduplicación diaria de incidentes evita avisos repetidos. No se arranca dentro de FastAPI. En Railway debe ejecutarse como un segundo servicio. Requiere esquema 006 y permisos de lectura/escritura sobre tablas analíticas y de notificaciones.

## Pruebas

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Sin servidor aislado se ejecutan las pruebas unitarias/de contrato y se omiten integraciones. La integración de lectura se habilita con `HIDRICO_TEST_MYSQL=1`, `HIDRICO_TEST_PORT` distinto de 3306 y `HIDRICO_TEST_DATABASE` con prefijo `hidrico_`.

Las pruebas de autenticación requieren además `HIDRICO_TEST_AUTH=1` y `HIDRICO_TEST_AUTH_DATABASE` con prefijo `hidrico_h8_`, base de prueba previamente migrada a 006. Insertan cuentas, organizaciones y sesiones de prueba y las conservan para inspección. Usan root sin contraseña únicamente en la instancia temporal local; nunca contra el servicio del usuario o el piloto. No inician MySQL automáticamente. Resultado histórico del hito 8: 36 pruebas aprobadas en MySQL 8.0.43.

## Dependencias y estado

`requirements.in` explica dependencias directas y rangos; `requirements.txt` fija las versiones ensayadas. FastAPI/Pydantic validan contratos, pydantic-settings carga configuración y SQLAlchemy/Psycopg conecta a PostgreSQL. Uvicorn ejecuta HTTP. pytest/httpx y validadores de JSON/OpenAPI son herramientas de desarrollo.

Pruebas realizadas con Python 3.12.2, FastAPI 0.141.1, SQLAlchemy 2.0.54 y MySQL 8.0.43 aislado: 21 aprobadas; prueba HTTP real con live/ready 200; dependencias coherentes según pip check. Dos advertencias de deprecación de herramientas de pruebas (httpx/TestClient y BlockingPortal) no impidieron ejecución y quedan pendientes de actualización coordinada.

La aplicación no crea ni modifica tablas al arrancar. Engine se crea y libera durante lifespan; consultas síncronas se ejecutan desde endpoints síncronos. Se distinguen vivo, no disponible y esquema incompatible. Readiness no certifica todo el esquema ni los permisos futuros: verifica conectividad y registro de versiones.

La ingesta HTTP inicial está disponible en `POST /api/v1/iot/mensajes` y valida/deduplica telemetría antes de confirmar. No desplegar todavía como producto: faltan validar correo real, interfaces, MQTT, TLS de despliegue/DB según topología y otros endpoints. El token de diagnóstico es una credencial operativa separada de las sesiones de usuario. En modo pilot se ocultan documentación y OpenAPI; el proxy debe restringir diagnósticos a operadores autorizados. Las cabeceras de proxy deben confiarse únicamente en un proxy propio al desplegar; no aceptar X-Forwarded-For arbitrario para los límites de intentos.

Para sumar las pruebas administrativas, habilitar `HIDRICO_TEST_ADMIN=1` y `HIDRICO_TEST_ADMIN_DATABASE=hidrico_h9_admin` sobre una base aislada migrada a 006, usando el mismo puerto de pruebas. Resultado histórico: **44 pruebas aprobadas** antes de la migración 006, con dos advertencias de deprecación ya descritas. El adaptador de correo de pruebas no envía mensajes reales.
