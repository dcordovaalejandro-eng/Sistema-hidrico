# Backend — identidad, administración y analítica

> **Despliegue actual:** PostgreSQL/Supabase mediante `DATABASE_URL` y Psycopg.
> Railway ejecuta el `Dockerfile` de la raíz. Ver
> [Railway + Supabase + Cloudflare](../docs/DESPLIEGUE_RAILWAY_SUPABASE.md).
> Las secciones sobre MySQL documentan las pruebas históricas y no deben usarse
> para configurar el despliegue nuevo.

Analítica baseline implementada en `/api/v1/analytics`: patrones, predicciones 6/12/24 h, ejecución persistida y alertas con ciclo de estados. Ver [guía de analítica](../docs/ANALITICA_IMPLEMENTACION.md). La cuenta de aplicación requiere además SELECT/INSERT/UPDATE en `analytics_ejecuciones`, `alertas_predictivas`, `alertas` y `notificaciones`; sin permisos DDL.

Pruebas analíticas: `python -m pytest tests/test_analytics.py`. Integración: habilitar `HIDRICO_TEST_ANALYTICS=1`, `HIDRICO_TEST_ADMIN_DATABASE=hidrico_h9_analytics_test` y `HIDRICO_TEST_PORT` en una instancia aislada migrada a 006; ejecutar `tests/test_analytics_mysql.py`. Nunca usar la base del piloto.

Para exportar datos PostgreSQL físicos al pipeline offline, usa `scripts/build_real_analytics_dataset.py` sólo con autorización documentada y una instancia aislada/de lectura. Requiere IDs de organización e instalación, cadencia documentada, ventana UTC de días completos de Lima (máximo 42 días), corte fijo de recepción, referencia no secreta de autorización y un directorio de salida nuevo. Ejemplo:

```powershell
python scripts/build_real_analytics_dataset.py --organizacion-id 12 --instalacion-id 34 --sensor-id 56 --cadencia-segundos 10 --inicio-utc 2026-09-01T05:00:00Z --fin-utc 2026-09-08T05:00:00Z --snapshot-utc 2026-10-09T05:00:00Z --autorizacion-ref ticket-123 --output outputs/real-12-34
```

El exportador verifica el esquema 001–009, fija la transacción como `REPEATABLE READ READ ONLY`, limita la consulta por propietario/instalación y `recibido_en`, conserva hora de disponibilidad y hashes de artefactos. No exporta secretos ni incluye la referencia de autorización en claro. La prueba disponible usa sólo un fixture en PGlite; antes de usar una fuente física, verifica autorización, esquema, calidad/calibración y retención local. Evalúa con `python scripts/evaluate_forecast.py --help` según el contrato del evaluador.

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
- `GET /health/live`: proceso vivo, sin acceder a PostgreSQL.
- `GET /health/ready`: requiere `X-Diagnostics-Token` con el valor configurado; verifica conexi?n y secuencia exacta de versiones 001?009.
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

Sin `--interval-seconds`, hace una sola pasada para que pueda invocarse desde un programador externo. Sólo procesa instalaciones activas con dispositivos `real` no revocados; no analiza el origen simulado. Un bloqueo asesorio PostgreSQL impide pasadas concurrentes, cada instalación se confirma por separado y el resultado imprime cantidades y los IDs de instalaciones fallidas sin exponer SQL ni datos personales. La deduplicación diaria de incidentes evita avisos repetidos. No se arranca dentro de FastAPI. En Railway debe ejecutarse como un segundo servicio. Requiere esquema PostgreSQL 009 y permisos de lectura/escritura sobre tablas analíticas y de notificaciones.

## Pruebas

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Sin servidor aislado se ejecutan las pruebas unitarias/de contrato y se omiten integraciones. La integración de lectura se habilita con `HIDRICO_TEST_MYSQL=1`, `HIDRICO_TEST_PORT` distinto de 3306 y `HIDRICO_TEST_DATABASE` con prefijo `hidrico_`.

Para las integraciones PostgreSQL por protocolo sobre PGlite local (sin credenciales ni servicios externos), instala antes `npm ci --prefix database/supabase/tests` y ejecuta `tests/test_postgresql_wire.py` con `HIDRICO_TEST_PGLITE=1` y `EXPECTED_SCHEMA_VERSION=009`. El módulo levanta y detiene su propio servidor temporal de loopback. Consulta [la guía del harness](../database/supabase/tests/README.md) para el comando PowerShell y sus limitaciones; estos tests no certifican un servidor PostgreSQL nativo ni MQTT/TLS. El esquema 008 separa `sensores.monitoreo_habilitado` del ciclo de vida: `PATCH /api/v1/organizaciones/{org}/instalaciones/{site}/sensores/{sensor}/monitoreo` exige confirmación explícita y motivo; cada lectura conserva el estado de monitoreo al recibirse, y analítica exige estado habilitado actual y al capturar. El esquema 009 añade `POST/GET /api/v1/analytics/incidents/{id}/feedback`: etiquetas append-only de evento con evidencia acotada, lectura limitada a miembros de la instalación y auditoría; no modifica la alerta.

Las pruebas de autenticación requieren además `HIDRICO_TEST_AUTH=1` y `HIDRICO_TEST_AUTH_DATABASE` con prefijo `hidrico_h8_`, base de prueba previamente migrada a 006. Insertan cuentas, organizaciones y sesiones de prueba y las conservan para inspección. Usan root sin contraseña únicamente en la instancia temporal local; nunca contra el servicio del usuario o el piloto. No inician MySQL automáticamente. Resultado histórico del hito 8: 36 pruebas aprobadas en MySQL 8.0.43.

## Dependencias y estado

`requirements.in` explica dependencias directas y rangos; `requirements.txt` fija las versiones ensayadas. FastAPI/Pydantic validan contratos, pydantic-settings carga configuración y SQLAlchemy/Psycopg conecta a PostgreSQL. Uvicorn ejecuta HTTP. pytest/httpx y validadores de JSON/OpenAPI son herramientas de desarrollo.

Pruebas realizadas con Python 3.12.2, FastAPI 0.141.1, SQLAlchemy 2.0.54 y MySQL 8.0.43 aislado: 21 aprobadas; prueba HTTP real con live/ready 200; dependencias coherentes según pip check. Dos advertencias de deprecación de herramientas de pruebas (httpx/TestClient y BlockingPortal) no impidieron ejecución y quedan pendientes de actualización coordinada.

La aplicación no crea ni modifica tablas al arrancar. Engine se crea y libera durante lifespan; consultas síncronas se ejecutan desde endpoints síncronos. Se distinguen vivo, no disponible y esquema incompatible. Readiness no certifica todo el esquema ni los permisos futuros: verifica conectividad y registro de versiones.

La ingesta HTTP inicial está disponible en `POST /api/v1/iot/mensajes` y valida/deduplica telemetría antes de confirmar. No desplegar todavía como producto: faltan validar correo real, interfaces, MQTT, TLS de despliegue/DB según topología y otros endpoints. El token de diagnóstico es una credencial operativa separada de las sesiones de usuario. En modo pilot se ocultan documentación y OpenAPI; el proxy debe restringir diagnósticos a operadores autorizados. Las cabeceras de proxy deben confiarse únicamente en un proxy propio al desplegar; no aceptar X-Forwarded-For arbitrario para los límites de intentos.

Para sumar las pruebas administrativas, habilitar `HIDRICO_TEST_ADMIN=1` y `HIDRICO_TEST_ADMIN_DATABASE=hidrico_h9_admin` sobre una base aislada migrada a 006, usando el mismo puerto de pruebas. Resultado histórico: **44 pruebas aprobadas** antes de la migración 006, con dos advertencias de deprecación ya descritas. El adaptador de correo de pruebas no envía mensajes reales.


### PostgreSQL nativo aislado (opcional)

El harness `tests/test_postgresql_wire.py` puede apuntar a un servidor PostgreSQL desechable. El modo solo acepta `127.0.0.1`/`localhost` y una base cuyo nombre empiece por `hidrico_luna_test_`; no habilita conexiones a Supabase ni bases productivas. Para este checkpoint se usaron binarios EDB PostgreSQL 17.11 extraidos bajo `D:\tools\yaku-pg17\portable`, un cluster del usuario ligado a loopback y el esquema 001-009.

Con el servidor local iniciado y una base de prueba vacia ya cargada con `database/supabase/001_schema.sql`, desde `backend`:

```powershell
$env:HIDRICO_TEST_NATIVE_POSTGRES = '1'
$env:HIDRICO_TEST_NATIVE_DATABASE_URL = 'postgresql://postgres@127.0.0.1:55443/hidrico_luna_test_suffix?sslmode=disable'
$env:EXPECTED_SCHEMA_VERSION = '009'
.\.venv\Scripts\python.exe -m pytest tests/test_postgresql_wire.py -q
$testCode = $LASTEXITCODE
Remove-Item Env:HIDRICO_TEST_NATIVE_POSTGRES
Remove-Item Env:HIDRICO_TEST_NATIVE_DATABASE_URL
Remove-Item Env:EXPECTED_SCHEMA_VERSION
if ($testCode -ne 0) { exit $testCode }
```

Reemplaza `suffix` por el nombre real de tu base de ensayo. El cluster de checkpoint tambien valid? la migracion nativa 006->007 en una segunda base desechable. El harness debe seguir ejecut?ndose solo con loopback; el servidor usado en el checkpoint no se instala como servicio de Windows.

## Simulador persistente HidroSense (desarrollo local)

El comando `scripts/run_hydrosense_simulator.py` genera lecturas de prueba de caudal, nivel, presion, pH y turbidez con `origen=simulado`; requiere un UID que ya exista en inventario como dispositivo simulado y una credencial de dispositivo de prueba. No publica en MQTT ni controla actuadores. La cola FIFO SQLite usa WAL y sincronizacion completa, conserva mensajes hasta un ACK de aplicacion correlacionado (`uid`, `boot_id`, `secuencia`, estado y `mensaje_id`), reintenta mensajes tras una desconexion y empieza un nuevo `boot_id`/secuencia cuando se reinicia el proceso. El limite por defecto de 60.480 mensajes equivale a siete dias a una muestra cada diez segundos; `--max-messages 259200` configura el objetivo simulado de treinta dias. El espacio ocupado depende de la base SQLite y debe medirse en el dispositivo final.

Ejemplo para una API de ensayo local (no para produccion):

```powershell
$env:HIDRICO_DEVICE_CREDENTIAL = '<credencial-del-dispositivo-simulado>'
.\.venv\Scripts\python.exe scripts/run_hydrosense_simulator.py --uid SIM-HS-001 --spool .\var\simulator.sqlite --count 10 --interval 10
.\.venv\Scripts\python.exe scripts/run_hydrosense_simulator.py --uid SIM-HS-001 --spool .\var\simulator.sqlite --count 0
Remove-Item Env:HIDRICO_DEVICE_CREDENTIAL
```

El segundo comando solo vacia la cola existente. La CLI nunca recibe el secreto como argumento. HTTP sin TLS se admite unicamente a `localhost`/loopback; otros destinos deben usar HTTPS con validacion de certificado. Las pruebas unitarias cubren reinicio, orden, cola llena, caida, ACK incorrecto y restriccion de transporte. La prueba de integracion PostgreSQL-wire ejerce el servicio real: pierde la respuesta despues del commit, reintenta el mismo mensaje, recibe respuesta duplicada y verifica que quedan cinco mediciones y un solo mensaje persistidos. Esto valida el emulador/API en un entorno aislado; no certifica firmware, MQTT/TLS, persistencia microSD ni sensores fisicos.

## Registro guiado de calibracion

Nuevas calibraciones exigen `parametros.trazabilidad` con metodo, patron de referencia y fecha proxima. El backend agrega usuario responsable y fecha UTC de registro en la misma version de parametros JSONB; la auditoria registra metodo, patron, resultado y siguiente fecha. El resultado se fija como `registrada_no_verificada`: registrar coeficientes y un patron declarado no demuestra contraste fisico. El dashboard muestra metadatos nuevos y marca los registros heredados sin trazabilidad. El contrato OpenAPI se regenera con `scripts/update_openapi_contracts.py`; el cambio no requiere migracion porque usa el JSONB existente. Vigencias pasadas y futuras siguen siendo excluyentes; el caso de vigencia abierta/cerrada tiene consultas PostgreSQL distintas para evitar parametros NULL ambiguos.


## Puente de ingesta MQTT

El proceso scripts/run_mqtt_ingress.py recibe MQTT QoS 1 sobre TLS, valida tópico/UID y reenvía por bearer de dispositivo a la API IoT; ver [docs/INGRESO_MQTT.md](../docs/INGRESO_MQTT.md) para ACL, secretos, ACK manual y despliegue aislado. Requiere un broker de ensayo y un archivo de credenciales externas, ambos aún no configurados en este entorno.
