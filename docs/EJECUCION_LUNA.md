# EjecuciÃ³n del superprompt â€” Yaku Insight / HidroSense

## Objetivo y checkpoint

Ejecutar [`SUPER_PROMPT_LUNA.md`](../SUPER_PROMPT_LUNA.md) en este repositorio. Conservar los cambios previos y llevar los pendientes demostrables a un estado integrado, reproducible y verificado, dejando los bloqueos de equipo, servicio externo o mediciÃ³n explÃ­citos.

## Inicio de la ejecuciÃ³n â€” 9 de octubre de 2026

- Rama: `main`.
- `git status` inicial: `SUPER_PROMPT_LUNA.md` es el Ãºnico archivo no rastreado identificado; se conserva tal cual.
- El primer reconocimiento no encontrÃ³ `AGENTS.md` versionado mediante `rg`. Verificar rutas de instrucciones de nivel superior y directorios de Ã¡reas antes de editar cÃ³digo.
- La base documental [`ESTADO_ACTUAL.md`](../ESTADO_ACTUAL.md) tiene fecha de 6 de octubre y cita pruebas histÃ³ricas. Es referencia de partida, no resultado actualizado.
- Arquitectura documentada: FastAPI, PostgreSQL/Supabase y web servida por el backend; Railway es el entorno actual. MySQL en hitos antiguos es histÃ³rico.
- El estado describe inicio de sesiÃ³n real, analÃ­tica offline/online parcial, web conectada y scripts de procesamiento; plantea la migraciÃ³n a roles globales, rediseÃ±o web, Android, MQTT, firmware, hardware, actuadores, push y operaciÃ³n permanente como brechas.
- Objetivo inmediato de esta ejecuciÃ³n: obtener un baseline de pruebas seguro; revisar cÃ³digo, contratos y entornos disponibles; priorizar cambios acotados de extremo a extremo y actualizar la [`matriz ponderada`](MATRIZ_CAPACIDADES.md).

## Decisiones que se mantienen

- El plan maestro del 6 de octubre tiene precedencia sobre conflictos con el plan histÃ³rico del 1 de octubre. Se preservan requisitos histÃ³ricos compatibles identificados por el superprompt.
- No desplegar, escribir en datos reales, enviar mensajes ni accionar hardware. Preparar cambios comprobables en el repositorio y en entornos locales/aislados disponibles.
- No mostrar valores, contenidos ni secretos de `backend/.env`; comprobar Ãºnicamente si las variables de prueba requeridas existen.
- No afirmar que un test omitido pasÃ³, que Railway se comprobÃ³ ahora o que existe validaciÃ³n de campo.
- Verificar las instrucciones reales de prueba antes de lanzar la suite para evitar cualquier escritura en servicios del usuario.

## Registro de avance

| Hora / fecha | AcciÃ³n | Evidencia | Resultado y siguiente paso |
|---|---|---|---|
| 2026-10-09 | Reconocimiento de estado Git, rama y estructura de carpetas | Terminal: rama `main`; `git status --short` indica sÃ³lo `?? SUPER_PROMPT_LUNA.md`; inventario excluye entornos/dependencias grandes | Preservar el prompt; confirmar ausencia/rutas de instrucciones antes de editar Ã¡reas de cÃ³digo. |
| 2026-10-09 | Inicio de auditorÃ­a de producto | Lectura en UTF-8 de superprompt y primeros apartados de `ESTADO_ACTUAL.md` | Verificar en cÃ³digo los estados heredados, configuraciÃ³n local, pruebas e integraciÃ³n analÃ­tica antes de decidir cambios. |
| 2026-10-09 | CreaciÃ³n de matriz de 22 capacidades y checkpoint | [`MATRIZ_CAPACIDADES.md`](MATRIZ_CAPACIDADES.md); suma de pesos fijada en 100 antes de aceptar trabajo | 0/100 aceptado hasta demostrar cada criterio. Priorizar sesiones y datos mÃ³viles reales; mantener puertas P0. |
| 2026-10-09 | Suite backend completa | `Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location`: **96 aprobadas, 27 omitidas, 2 advertencias, 16.49 s**; flags de integraciÃ³n MySQL ausentes | El resultado no certifica PostgreSQL, Railway, hardware ni servicios externos. Las advertencias deprecadas pertenecen a `starlette.testclient` y `BlockingPortal`. |
| 2026-10-09 | Contratos, pruebas estÃ¡ticas web y pruebas locales Android | `node contracts/verify-contracts.cjs`: **53 operaciones, 59 esquemas, 1.442 verificaciones estructurales**. Web smoke, marca y analÃ­tica: pasan. `mobile`: `node --test src/demoData.test.js`, **2 aprobadas** | La verificaciÃ³n del contrato no prueba endpoints. Las pruebas Android originales prueban helpers de demo; Android aÃºn necesita conectarse a datos reales. Browser QA web sigue pendiente. |
| 2026-10-09 | AuditorÃ­a Android y API | `mobile/src/api.js`, `storage.js`, `App.js`, pantallas; `/api/v1/analytics/overview`, `/incidents` y `GET /api/v1/organizaciones/{id}/instalaciones` existentes | La app guardaba el JWT en AsyncStorage y el resumen/alertas mostraban demo tras iniciar sesiÃ³n. CAP-06 en curso: conexiÃ³n real, selecciÃ³n de sede y sesiÃ³n segura. |
| 2026-10-09 | VerificaciÃ³n de instrucciones y pruebas externas | No se encontrÃ³ `AGENTS.md` en la raÃ­z/proyectos/carpetas de Ã¡reas; Node 24.16, Python 3.12.2, Chrome disponible, `mobile/node_modules` y `backend/.venv` presentes; `backend/.env` sÃ³lo comprobado por existencia, no leÃ­do | AÃ±adir almacenamiento seguro compatible con Expo 51 y validar export Android; iniciar con Android emulator o dispositivo y revisiÃ³n de configuraciÃ³n. |

## Bloqueos y decisiones

1. **PostgreSQL aislado:** las 27 pruebas omitidas no demuestran integraciÃ³n con el esquema actual de PostgreSQL. Buscar un servicio estrictamente aislado; no conectar los tests a `.env` o al piloto.
2. **Android fÃ­sico/emulador:** la compilaciÃ³n/instalaciÃ³n requiere SDK y dispositivo/emulador disponible. La app debe configurarse con `EXPO_PUBLIC_API_BASE_URL` accesible desde ese dispositivo; `127.0.0.1` en un Android fÃ­sico no es el host de desarrollo.
3. **Hardware y campo:** aÃºn no existe instalaciÃ³n acreditada ni muestras calibradas. La evaluaciÃ³n cientÃ­fica usa Ãºnicamente los fixtures controlados y no puede cerrar validaciÃ³n de campo, actuadores o el objetivo del 90 %.
4. **Proveedor de notificaciones/SMTP, dominio y homelab:** faltan credenciales y cuentas verificables; avanzar con adaptadores y configuraciones sin envÃ­o o despliegue.

## ContinuaciÃ³n

Actualizar la hora local, filas verificadas de la matriz, archivos modificados, comandos exactos, resultados/omitidos, fallos resueltos y prÃ³ximo comando seguro al finalizar cada incremento de trabajo.


## EjecuciÃ³n y verificaciÃ³n final â€” 9 de octubre de 2026

- Android: almacenamiento JWT en `expo-secure-store` (clave histÃ³rica insegura retirada), cliente API real con renovaciÃ³n concurrente de sesiÃ³n y cierre local seguro; dashboard/alertas conectados a datos autorizados. `npm test`: 17/17 aprobadas. `npx expo export --platform android --clear`: bundle Hermes generado (1,88 MB; 707 mÃ³dulos). Esto no genera APK ni verifica ejecuciÃ³n en dispositivo.
- PredicciÃ³n: procesamiento opcional hora/dÃ­a mantiene el lÃ­mite de un millÃ³n de intervalos y forecasting horario. Backtest de seis semanas completado en 30 series simuladas; 90/90 combinaciones de horizontes 6/12/24 evaluables. Artefactos ignorados en `backend/outputs`; mÃ©tricas e IDs documentados en [`VALIDACION_PREDICTIVA.md`](VALIDACION_PREDICTIVA.md). CAP-13 no aceptada por carecer de validaciÃ³n con telemetrÃ­a real calibrada.
- Backend final: `backend/.venv/Scripts/python.exe -m pytest -q`: **99 aprobadas, 27 omitidas, 2 advertencias**. Los omitidos requieren integraciÃ³n MySQL, que no se habilitÃ³; esto no prueba PostgreSQL.
- Contratos: `node contracts/verify-contracts.cjs`: **53 operaciones, 59 esquemas, 1.442 comprobaciones estructurales**; no es un test de endpoints.
- Web: `node web/tests/smoke.cjs`, `brand.cjs`, `analytics.cjs`, `landing-browser.cjs`, `dashboard-browser.cjs`: todos pasan, incluidos Chrome desktop/mÃ³vil y dashboard.
- `git diff --check`: sin errores de whitespace; Git avisa que normalizarÃ¡ LF a CRLF en archivos editados. No se modificÃ³ `SUPER_PROMPT_LUNA.md`.
- No se obtuvo APK, no se ejecutÃ³ en Android, no se conectÃ³ a PostgreSQL real, no se desplegÃ³, no se enviaron mensajes ni se controlÃ³ hardware. Son pasos pendientes de recurso/aceptaciÃ³n externa.

Consulta [`BLOQUEOS_Y_DECISIONES.md`](BLOQUEOS_Y_DECISIONES.md) para la entrada externa concreta, su impacto y el procedimiento de reanudaciÃ³n.


## Incremento predictivo y PostgreSQL 007 â€” 9 de octubre de 2026

- AuditorÃ­a semÃ¡ntica detectÃ³ que el backend fabricaba 0.60/0.85 como `probabilidad`; web y demo las convertÃ­an en porcentajes pese a etiquetarlas heurÃ­sticas. El motor ahora devuelve `probabilidad: null` mientras no haya calibraciÃ³n, las interfaces dicen que no estÃ¡ disponible y sÃ³lo muestran porcentajes cuando el mÃ©todo es `calibrada`. Los datos demo se regeneran con el mismo motor y llevan nulo en las nueve alertas.
- PostgreSQL existente requiere [`002_alertas_sin_probabilidad_heuristica.sql`](../database/supabase/002_alertas_sin_probabilidad_heuristica.sql), que exige 006, conserva alertas/evidencia, habilita nulos, limpia scores histÃ³ricos y registra 007 en una transacciÃ³n. El esquema nuevo y la configuraciÃ³n de la app esperan 007. No se aplicÃ³ SQL: no hay cliente/servidor PostgreSQL disponible y las 27 pruebas de integraciÃ³n siguen omitidas. La migraciÃ³n estÃ¡ probada estÃ¡ticamente y requiere ensayo en base descartable antes de despliegue.
- Suite posterior al cambio: backend **100 aprobadas, 27 omitidas, 2 avisos**; Node mÃ³vil **17/17**; analytics/smoke/brand/demo web pasan; ambos tests de navegador Chrome pasan; export Expo Android vuelve a completar (bundle Hermes 1,88 MB); contrato estructural permanece en **1.442 comprobaciones**. Los tests backend se ejecutaron con `EXPECTED_SCHEMA_VERSION=007` sÃ³lo en el proceso de prueba; no se modificÃ³ el `.env` local.
- Una aserciÃ³n de interfaz conservaba el texto anterior. Se actualizÃ³ para comprobar que los porcentajes heurÃ­sticos no aparecen y que el usuario ve â€œProbabilidad no disponible (sin calibraciÃ³n)â€.

| 2026-10-09 | Verificacion PostgreSQL WASM y preparacion de identidad | Ejecutado `database/supabase/001_schema.sql` completo en PGlite temporal: versiones 001-007 y columna de probabilidad nullable. Fixture 006-007: heuristica nula, evidencia conservada, valor calibrado conservado; precondicion incorrecta rechazada con rollback. Anadido `database/supabase/preflight_roles_globales.sql` como diagnostico de solo lectura. | Evidencia util para sintaxis/transacciones PostgreSQL, no sustituye servidor Supabase/PostgreSQL aislado. La migracion del modelo de roles globales no se implementa hasta resolver cuentas mixtas/propiedad/roles heredados y validar la correspondencia explicita. El paquete temporal vive fuera del repositorio. |

| 2026-10-09 | Evaluacion cientifica de bandas predictivas | `backend/app/services/analytics/forecast_evaluation.py` v2 calibra radios conformales con validacion cronologica y mide cobertura/ancho en prueba sellada; agregados por horizonte y variable registrados en [VALIDACION_PREDICTIVA.md](VALIDACION_PREDICTIVA.md). ID: `9f92abc8bd1a5b8be948598a21cd94898551cdb9dae07253f87dbab2cd26fea9`. Suite inicial focalizada: **32 passed**. | Datos solo sinteticos; cobertura 95 % observada 91.89-93.60 %, por debajo de nominal. No promover ni exponer como probabilidad calibrada; hace falta historia real, evaluacion por sitio y control de deriva. |

| 2026-10-09 | Regresion del evaluador predictivo | Suite backend completa con `EXPECTED_SCHEMA_VERSION=007`: 102 aprobadas, 27 omitidas por integracion externa, 2 advertencias. Tras la ultima anotacion metodologica del evaluador, `tests/test_forecast_evaluation.py`: 6 aprobadas. `git diff --check` sin errores; Git avisa conversion LF/CRLF en archivos modificados. | Las 27 pruebas omitidas siguen requiriendo base MySQL/PostgreSQL aislada segun suite. Resultados predictivos continuan limitados a datos sinteticos. |

| 2026-10-09 | Mejora del diagnostico previo a roles globales | `database/supabase/preflight_roles_globales.sql` ahora incluye todas las organizaciones activas, el conteo de administradores y sus candidatos, incluidos registros con cero o un candidato. Prueba PGlite con cuatro organizaciones de fixture confirmo conteos 2/1/0/0, las otras cuatro consultas de riesgo y que el conteo de membresias no cambia. README actualizado. | El candidato unico no demuestra titularidad. Diagnostico solo probado contra fixture en PostgreSQL WASM; falta ejecutarlo sobre una copia aislada con datos actuales antes de disenar el mapeo definitivo. |

| 2026-10-09 | Suite reproducible de PostgreSQL WASM | Se agrego `database/supabase/tests` con dependencia de desarrollo PGlite fijada y `npm test`: valida esquema fresco 001-007, migracion real 006-007 con evidencia/calibradas conservadas, rechazo de version incorrecta tras rollback y las cinco consultas del preflight sin escrituras. Resultado: **OK**. | La suite prueba PostgreSQL embebido en memoria; en esta etapa se usaba solo PGlite; despues se habilito PostgreSQL 17.11 local y pasaron 5/5 pruebas nativas. |

| 2026-10-09 | Localizacion del dashboard ES/EN | `web/i18n.js` agrega selector persistente como preferencia no sensible, actualiza `html lang`, fecha local, etiquetas y errores habituales; traduce contenido dinamico, opciones, valores booleanos y atributos accesibles en dashboard y configuracion. Se retiro del mensaje 503 la referencia obsoleta a migracion 005. Chrome valida menu, hero, estado vacio, errores 403/500/503, formulario y tabla en ambos idiomas, recarga persistida y controles visibles a 390 px. Suite web completa (`analytics`, `brand`, `demo`, `smoke`, `landing-browser`, `dashboard-browser`): todas pasan. | No es traduccion exhaustiva: textos de negocio devueltos por API y textos en otras paginas siguen parcialmente en espanol. CAP-05 sigue en curso; falta cubrir todos los flujos y evaluar accesibilidad. |

| 2026-10-09 | Tema claro/oscuro del dashboard | `web/i18n.css` incorpora paleta oscura para estructura, tarjetas, formularios, tablas, alertas y dialogos; `web/i18n.js` agrega control accesible `aria-pressed` y guarda `yaku.ui.theme` separado de credenciales. Chrome verifica colores calculados en ambos temas, formulario de configuracion en oscuro y persistencia tras recarga; el control ES/EN sigue operativo. | Preferencia local sin sincronizacion entre dispositivos. Hace falta revisar contraste visual de todos los componentes y ampliar la cobertura fuera del dashboard antes de aceptar el modo oscuro como producto completo. |

| 2026-10-09 | Integracion del overview analitico en web | `web/analytics.js` ahora obtiene patrones, pronosticos y riesgos con una llamada a `/api/v1/analytics/overview` y aplica el filtro de variable en esa consulta. Alertas guardadas mantienen consulta paginada separada. `node tests/analytics.cjs` comprueba respuesta consolidada, filtro, riesgo, escape y carrera entre instalaciones; `node tests/dashboard-browser.cjs` mantiene la integracion en Chrome. | Baja una llamada/cÃ¡lculo HTTP para la vista principal, pero no hay medicion de percentiles ni carga representativa; CAP-07 sigue pendiente de esos ensayos. |

| 2026-10-09 | Chequeo de nombres accesibles en Chrome | `dashboard-browser.cjs` consulta `Accessibility.getFullAXTree` sobre el dashboard movil y la configuracion oscura; botones, enlaces, cajas de texto y selectores visibles deben exponer nombre accesible. Resultado: sin controles sin nombre. La suite Chrome pasa. | El nombre accesible y contraste automatizado se comprobaron en estados seleccionados; faltan pruebas exhaustivas de teclado, lectores de pantalla, otras rutas y estados. |

| 2026-10-09 | Auditoria automatizada WCAG 2.1 AA | Se fijo `axe-core` 4.14.0 en `web/tests/package.json` y lockfile; `npm ci` instala sin vulnerabilidades. `dashboard-browser.cjs` audita reglas WCAG 2.0/2.1 A/AA en ocho estados de dashboard/cuenta/configuraciÃ³n ES/EN, claro/oscuro y mÃ³vil. Primeros pases encontraron contraste bajo en textos secundarios y botÃ³n de cierre de sesiÃ³n, ademÃ¡s de discordancia entre etiqueta visible/nombre accesible del selector de idioma; se corrigieron colores y etiqueta visible. Los ocho estados pasan con cero violaciones. Chrome tambiÃ©n envÃ­a ocho pulsaciones Tab reales en vista mÃ³vil y verifica foco visible en cada control alcanzado. Suite `analytics`, `brand`, `demo`, `smoke`, `landing-browser` y `dashboard-browser`: todas pasan. | La automatizaciÃ³n no cubre WCAG completo ni sustituye pruebas con lector de pantalla; quedan otras pÃ¡ginas, estados y secuencias de teclado fuera de la auditorÃ­a. CAP-05 continÃºa en curso. |

| 2026-10-09 | Cobertura del contrato de telemetrÃ­a HidroSense | `backend/tests/test_iot_models.py`: **17 aprobadas**. Cubre timestamp UTC y precisiÃ³n, secuencia cero/canÃ³nica, campos desconocidos, procedencia/origen, mÃ¡ximo de lecturas, lectura ausente sin convertirla en cero, magnitudes, calidad y epoch del contador, estados y duplicados de canal. | La prueba valida el contrato Pydantic; no prueba persistencia, transacciÃ³n, credenciales/deduplicaciÃ³n en PostgreSQL ni MQTT/TLS. IntegraciÃ³n sigue limitada por falta de PostgreSQL aislado y broker autorizado. |

| 2026-10-09 | RegresiÃ³n backend tras el contrato IoT | Desde `backend`: `$env:EXPECTED_SCHEMA_VERSION='007'; .\.venv\Scripts\python.exe -m pytest -q`: **119 aprobadas, 31 omitidas y 2 advertencias**. `npm ci` y `npm test` de `database/supabase/tests`: OK, sin vulnerabilidades reportadas. | 31 casos se omiten en la suite Python general; cuatro pruebas PostgreSQL-wire PGlite se ejecutan por separado. |

| 2026-10-09 | Integraci?n IoT e identidad contra PostgreSQL-wire PGlite | `HIDRICO_TEST_PGLITE=1 EXPECTED_SCHEMA_VERSION=007 python -m pytest tests/test_postgresql_wire.py -q`: **5 aprobadas**. FastAPI/Psycopg contra esquema 001-007 valida persistencia/calibraci?n de telemetr?a, reintentos deduplicados, credenciales/origen inv?lidos, conflictos y rollback; tambi?n registro, solicitud de recuperaci?n gen?rica, hash del token, separaci?n de prop?sito, un solo uso, revocaci?n de sesiones y login con la clave nueva. | PGlite Socket permite integracion local por protocolo; el modo nativo equivalente pasa 5/5 en PostgreSQL 17.11 aislado. Ambos dejan pendientes Supabase gestionado, TLS/RLS, MQTT/broker y carga concurrente. Ver [gu?a PGlite](../database/supabase/tests/README.md). |

## Disponibilidad causal y extracto fÃ­sico â€” 9 de octubre de 2026

| VerificaciÃ³n | Resultado | LÃ­mite |
|---|---|---|
| Pipeline as-of | `processing.py` propaga `available_at`, calcula lags y medias con lecturas disponibles al corte de origen, y etiqueta agregados/objetivos con su disponibilidad. Contradicciones de duplicados se rechazan; procedencia y disponibilidad forman parte del hash del dataset. | Si fuentes previas no incluyen `available_at`, el manifiesto registra la hipÃ³tesis explÃ­cita `timestamp_when_available_at_is_missing`; una fuente real debe aportar `recibido_en`. |
| CalibraciÃ³n real | Una observaciÃ³n marcada vÃ¡lida/sospechosa con origen real y sin `calibracion_id` se rechaza. Prueba especÃ­fica en `tests/test_processing.py`. | No sustituye certificado, tolerancias, vigencia ni verificaciÃ³n fÃ­sica del patrÃ³n. |
| ExportaciÃ³n fÃ­sica | `scripts/build_real_analytics_dataset.py` filtra origen real, organizaciÃ³n/instalaciÃ³n y sensor opcional; fija snapshot de recepciÃ³n y usa transacciÃ³n de solo lectura `REPEATABLE READ`. Manifiesto contiene hash de consulta, archivos, corte y SHA-256 de referencia de autorizaciÃ³n. Prueba con fixture de telemetrÃ­a vÃ­a PostgreSQL-wire. | La prueba usa PGlite y fixture creado por la suite, no telemetrÃ­a de una instalaciÃ³n. AutorizaciÃ³n efectiva, PostgreSQL nativo, retenciÃ³n y datos reales siguen pendientes. |
| Backtest | Las etiquetas de entrenamiento/validaciÃ³n se admiten sÃ³lo si estaban disponibles antes de cada corte; el bloque de prueba queda sellado y la particiÃ³n usa lÃ­mites enteros deterministas. | MÃ©tricas sÃ³lo sintÃ©ticas, sin promociÃ³n del modelo. |
| Suite backend | `$env:EXPECTED_SCHEMA_VERSION='007'; .\.venv\Scripts\python.exe -m pytest -q`: **124 aprobadas, 32 omitidas, 2 advertencias**. Suite dedicada: `$env:EXPECTED_SCHEMA_VERSION='007'; $env:HIDRICO_TEST_PGLITE='1'; .\.venv\Scripts\python.exe -m pytest tests/test_postgresql_wire.py tests/test_processing.py tests/test_forecast_evaluation.py -q`: **27 aprobadas, 2 advertencias**. | Las 32 omitidas dependen de servicios de integraciÃ³n externos; PGlite no certifica producciÃ³n. |

CorrecciÃ³n del backtest: `forecast_evaluation.py` v3 desplaza el corte al inicio del objetivo, usa las 24 horas completas previas disponibles y descarta cualquier feature que llegÃ³ despuÃ©s de ese origen. Una prueba especÃ­fica verifica que una lectura tardÃ­a reduce las muestras de validaciÃ³n en vez de filtrar retrospectivamente. El backtest reproducible mantiene 90/90 combinaciones sintÃ©ticas; el Ã¡rbol fue elegido en 80/90. Se actualizaron mÃ©tricas, coberturas e ID en [VALIDACION_PREDICTIVA.md](VALIDACION_PREDICTIVA.md): `f67c0bc407ec8e442c8b7b1a44652f6ad2aad201a37539c05bd741522ef378cc`. SÃ³lo prueba sintÃ©tica; CAP-13 sigue sin aceptaciÃ³n de campo.

Interfaz predictiva web: cada pronostico muestra que su intervalo es orientativo y heuristico no calibrado, en concordancia con Android y con el contrato de riesgos sin probabilidad calibrada. `node web/tests/analytics.cjs` pasa; Chrome verifica la etiqueta bilingue ES/EN en el dashboard y las auditorias WCAG del flujo. Suite web completa: analytics, brand, demo, smoke, dashboard-browser y landing-browser pasan; sin cambios en probabilidad de riesgo.

## Android: APK autocontenido generado; aceptacion fisica pendiente

La suite movil pasa **17/17**. Expo exporta bundle Hermes Android de 1.883.912 bytes (`AppEntry-66d54b90139cdb3fe854fbd8afd1ea95.hbc`, SHA-256 `369a4eb5d327310b9db21b3b1aaeba6e4595ea7e14a5469227d7803396390807`). Se instalaron JDK Temurin 17 y Android SDK/Build Tools 34 de forma portable en `D:\tools`. `mobile/app.json` configura `expo-splash-screen` y `expo-system-ui`.

`gradlew assembleRelease --no-daemon` termino con **BUILD SUCCESSFUL**. APK release universal autocontenido (arm64-v8a, armeabi-v7a, x86, x86_64), 63.293.536 bytes: [mobile/dist/yaku-insight-pilot.apk](../mobile/dist/yaku-insight-pilot.apk). Incluye `assets/index.android.bundle` de 1.112.920 bytes. `aapt` confirma `com.yakuinsight.mobile`, minSdk 23, targetSdk 34; `apksigner verify` y `zipalign -c 4` pasan. SHA-256: `2DFB10C32D008BB54D4A11AE77628C2980710DD628A22C82A1905F576F6191DB`. El build variant es release, pero usa certificado Android Debug; sirve para pruebas de piloto y no para Play Store/distribucion final. `adb devices -l` no detecta dispositivo, asi que no se ha instalado ni aceptado en hardware. QR y push no estan implementados.

PostgreSQL nativo aislado: tras comprobar que el instalador EDB exige elevacion, se descargo el ZIP oficial de binarios 17.11 en `D:\tools\yaku-pg17\portable` (SHA-256 local `6EABDF00D2893713B75DB4336A23C3FDF505F056E217EC6E2E95D901750CFEA3`). Se inicializo un cluster local del usuario, sin servicio Windows, con escucha exclusiva en `127.0.0.1:55443`. En base desechable 007, `HIDRICO_TEST_NATIVE_POSTGRES=1 ... pytest tests/test_postgresql_wire.py -q`: **5 aprobadas**, 2 avisos deprecados. En otra base se aplico esquema 006 de `HEAD`, se ejecuto `002_alertas_sin_probabilidad_heuristica.sql` y se verifico version 007: probabilidad heuristica `NULL`, metodo actualizado y evidencia conservada; probabilidad calibrada `0.78` intacta. El modo nativo del harness rechaza DSN fuera de loopback y bases sin prefijo `hidrico_luna_test_`. Esto no prueba Supabase gestionado, TLS/RLS, carga concurrente ni despliegue. PostgreSQL se detuvo con `pg_ctl -D D:\tools\yaku-pg17\portable\data -m fast -w stop`; no hay servicio instalado.

Para reproducir con los mismos binarios ya extraidos, desde PowerShell (ajusta la ruta de la base a un nombre nuevo con prefijo `hidrico_luna_test_`):

```powershell
$pg = 'D:\tools\yaku-pg17\portable\binaries\pgsql\bin'
& "$pg\pg_ctl.exe" -D 'D:\tools\yaku-pg17\portable\data' -l 'D:\tools\yaku-pg17\portable\postgres.log' -o '-h 127.0.0.1 -p 55443' -w -t 60 start
& "$pg\createdb.exe" -h 127.0.0.1 -p 55443 -U postgres hidrico_luna_test_rerun
& "$pg\psql.exe" -X -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 55443 -U postgres -d hidrico_luna_test_rerun -f 'database/supabase/001_schema.sql'
Set-Location backend
$env:HIDRICO_TEST_NATIVE_POSTGRES = '1'
$env:HIDRICO_TEST_NATIVE_DATABASE_URL = 'postgresql://postgres@127.0.0.1:55443/hidrico_luna_test_rerun?sslmode=disable'
$env:EXPECTED_SCHEMA_VERSION = '007'
.\.venv\Scripts\python.exe -m pytest tests/test_postgresql_wire.py -q
$testCode = $LASTEXITCODE
Remove-Item Env:HIDRICO_TEST_NATIVE_POSTGRES, Env:HIDRICO_TEST_NATIVE_DATABASE_URL, Env:EXPECTED_SCHEMA_VERSION
Set-Location ..
& "$pg\pg_ctl.exe" -D 'D:\tools\yaku-pg17\portable\data' -m fast -w stop
if ($testCode -ne 0) { exit $testCode }
```

La prueba de migracion uso una segunda base desechable inicializada con el esquema version 006 extraido de `HEAD`, seguida de `002_alertas_sin_probabilidad_heuristica.sql`; los resultados anteriores documentan las verificaciones de valores. La ruta EDB se ofrece oficialmente como ZIP para usuarios avanzados en [PostgreSQL para Windows](https://www.postgresql.org/download/windows/) y [binarios EDB](https://www.enterprisedb.com/download-postgresql-binaries).

## Incremento verificado: ciclo de monitoreo de sensores y esquema 008 (2026-10-09)

Se implementÃ³ `monitoreo_habilitado` separado del retiro fÃ­sico (`activo`). Un sensor con monitoreo deshabilitado continÃºa aceptando y persistiendo lecturas diagnÃ³sticas; cada mediciÃ³n fija `monitoreo_habilitado_en_captura`, por lo que volver a habilitar el sensor no reincorpora datos capturados durante la exclusiÃ³n. Las consultas analÃ­ticas sÃ³lo usan sensores activos y actualmente habilitados, y mediciones tomadas con monitoreo habilitado. El cambio requiere actor, motivo y confirmaciÃ³n, y la auditorÃ­a conserva los estados anterior/nuevo. El contrato de API exige `confirmado=true` y motivo de al menos ocho caracteres.

Se aÃ±adiÃ³ la migraciÃ³n MySQL histÃ³rica `database/migrations/007_monitoreo_sensores.sql`, la migraciÃ³n PostgreSQL `database/supabase/003_monitoreo_sensores.sql` para upgrade 007â†’008 y el esquema consolidado nuevo 001â€“008. El script de upgrade MySQL incorpora la versiÃ³n 007; el backend, readiness y worker de analÃ­tica requieren 008. Los defaults dejan sensores y mediciones previas como monitoreados, sin alterar datos existentes.

VerificaciÃ³n: `npm test` valida esquema fresco 001â€“008 y los upgrades PostgreSQL 006â†’007â†’008; backend completo **124 aprobadas, 33 omitidas, 2 avisos**; PostgreSQL-wire/PGlite **6/6** y PostgreSQL 17.11 nativo **6/6**, incluyendo autenticaciÃ³n de administrador, toggle con audit trail, persistencia diagnÃ³stica, exclusiÃ³n analÃ­tica tras reactivaciÃ³n y rechazo sin confirmaciÃ³n. El servidor nativo quedÃ³ detenido. `git diff --check` se repetirÃ¡ tras este incremento.

LÃ­mite abierto: el backend no expone una interfaz web/mÃ³vil para advertir sobre el riesgo, recoger la confirmaciÃ³n humana y el motivo; el endpoint la exige, pero la acciÃ³n de producto no estÃ¡ conectada. Tampoco hay ensayo de esta migraciÃ³n en MySQL 8/Supabase gestionado. No aplicar el esquema/migraciÃ³n a un destino externo sin ventana, copia y aceptaciÃ³n del entorno.
## Incremento verificado: etiquetas de resultado de incidentes y esquema 009 (2026-10-09)

Se agregÃ³ `retroalimentacion_alertas` como historial append-only y los endpoints `POST/GET /api/v1/analytics/incidents/{id}/feedback`. Los miembros autorizados de la instalaciÃ³n pueden anexar `fuga_confirmada`, `uso_normal`, `falla_sensor`, `falso_positivo` o `indeterminado`, con hasta 20 pares de evidencia acotada; la consulta valida el alcance del incidente y pagina. Cada alta agrega auditorÃ­a; no actualiza `alertas`, `alertas_predictivas` ni su evidencia original. La tabla y su migraciÃ³n estÃ¡n incluidas en el esquema PostgreSQL consolidado y MySQL histÃ³rico.

La suite SQL `npm test` valida esquema fresco 001â€“009 y migraciones 006â†’007, 007â†’008 y 008â†’009. La integraciÃ³n PostgreSQL-wire/PGlite pasa **7/7** y PostgreSQL 17.11 nativo **7/7**, cubriendo migraciÃ³n 008â†’009, etiquetas repetidas append-only, alcance de membresÃ­a, evidencia, auditorÃ­a y alerta original sin cambios. El OpenAPI analÃ­tico se regenerÃ³ desde FastAPI y contratos estructurales pasan **1.442 comprobaciones**. Backend completo final: 126 aprobadas, 34 omitidas y dos avisos deprecados; PGlite y PostgreSQL nativo pasan 7/7.

LÃ­mite: no hay aÃºn flujo visual en web/Android que recoja estas etiquetas, ni suficientes incidentes de campo para estimar precisiÃ³n, recall o falsas alarmas. La captura prepara la evaluaciÃ³n, no constituye validaciÃ³n del modelo.
## Incremento verificado (2026-10-10): monitoreo web y retroalimentacion visual

La configuracion web ahora expone el estado `monitoreo_habilitado` por sensor y permite cambiarlo a administradores mediante confirmacion, motivo de al menos 8 caracteres y llamada al endpoint auditado. El aviso aclara que las lecturas posteriores al apagado se guardan solo para diagnostico y no entran en analitica/alertas/control; las lecturas diagnosticas existentes siguen excluidas al reactivar. La prueba Chrome `web/tests/dashboard-browser.cjs` verifica el texto, el motivo y el cuerpo PATCH; pasa con auditorias WCAG en configuracion ES/EN, claro/oscuro y movil.

El mismo dashboard muestra incidentes persistidos y permite anexar etiquetas de resultado con evidencia; la prueba de navegador comprueba el POST. `node web/tests/analytics.cjs`, `brand.cjs`, `demo.cjs`, `smoke.cjs`, `dashboard-browser.cjs` y `git diff --check` pasan. `landing-browser.cjs` falla en la asercion de contenido de escritorio y requiere investigacion separada. No se ejecuto nuevamente el backend porque este incremento afecta solo la interfaz.

La base de datos mantiene esquema 009. El control de monitoreo y la captura de feedback tienen flujo visual local, pero siguen pendientes el despliegue gestionado, pruebas con usuarios/lector de pantalla, el ciclo de datos de campo y la calibracion/validacion predictiva con eventos reales. Esta actualizacion corrige los checkpoints previos de 8/9 de octubre que decian que faltaba interfaz.

### Incremento 10 de octubre de 2026 â€” emulador persistente de telemetria

Se implemento `backend/app/services/iot_simulator.py` y su CLI de desarrollo. La cola FIFO persiste en SQLite, limita capacidad a 60.480 mensajes, asigna nuevo `boot_id` por reinicio y conserva entradas hasta el ACK correlacionado del servidor. Solo envia como `origen=simulado`; valida HTTPS para destinos externos y permite HTTP sin TLS solo en loopback. La suite del emulador pasa 4/4. La integracion con PGlite (esquema 009) pasa 8/8: el ensayo pierde el ACK despues de confirmar el commit, reintenta y verifica respuesta duplicada sin duplicar persistencia (1 mensaje y 5 mediciones). Se documenta que esto no es firmware ni broker MQTT y no sustituye calibracion ni ensayo fisico.

## Validacion posterior al emulador (2026-10-10)

Suite backend completa con `EXPECTED_SCHEMA_VERSION=009`: 130 aprobadas, 35 omitidas, 2 advertencias de deprecacion. Las ocho integraciones PostgreSQL-wire/PGlite pasan, incluida la simulacion persistente y el commit con respuesta perdida; suite SQL 001-009 y migraciones 006->007->008->009 pasan. Scripts web actuales: dashboard Chrome (monitoreo/feedback y WCAG), analytics, brand, demo, smoke y landing-browser pasan. `git diff --check` queda como chequeo final antes del proximo incremento. No se ejecuto integracion nativa de nuevo en este bloque; la prueba PGlite no equivale a PostgreSQL administrado.

### Incremento 2026-10-10 â€” evaluacion independiente por evento

Se implementaron `analytics/event_evaluation.py` y `scripts/evaluate_incidents.py`. El evaluador exige ledger externo de eventos, alertas completas y ventanas de cobertura con procedencia unica; empareja uno a uno por instalacion/clase con anticipacion maxima, reporta precision/recall/F1, falsa alarma por instalacion-dia, mediana de anticipacion, intervalos Wilson y limitaciones. Unit tests 4/4 cubren matching, alerta no reutilizable, origen, timestamps, cobertura solapada y denominadores vacios. No se ejecuta con datos del piloto porque no existe ledger de campo independiente; no genera metricas comerciales ni precision simulada presentada como real.

## Verificacion integral (2026-10-10, despues de evaluacion por eventos)

El backend completo vuelve a pasar con `EXPECTED_SCHEMA_VERSION=009`: 135 pruebas aprobadas, 35 omitidas por dependencias externas/configurables y 2 advertencias de deprecacion. PostgreSQL-wire/PGlite pasa 8/8, incluyendo el emulador con commit/reintento. El evaluador de eventos y su CLI pasan 5 pruebas; emulador local 4 pruebas. Suite SQL consolidada 001-009 y seis flujos web pasan. `git diff --check` sale con codigo 0 (Git solo avisa sobre normalizacion CRLF de archivos existentes). No se crean servicios persistentes ni se ejecutan cambios contra bases externas.

La salida del evaluador incluye manifiesto con SHA-256, bytes y cantidad de filas de eventos, alertas y cobertura; no imprime las rutas de entrada. Suite final posterior: 135 passed / 35 skipped y PGlite 8/8 (verificar SQL); PostgreSQL nativo queda apagado.

## Reproducibilidad del evaluador de eventos â€” 10 de octubre de 2026

El CLI ahora calcula las filas y el manifiesto desde los mismos bytes leÃ­dos una sola vez, para que el SHA-256 corresponda al snapshot efectivamente evaluado. Rechaza alias de ruta entre eventos/alertas/cobertura y evita sobrescribir una fuente con `--output`. Verificado con `backend/tests/test_incident_evaluation_cli.py` y `backend/tests/test_event_evaluation.py`: **6/6 aprobadas**; la prueba compara el digest con los bytes originales y confirma que el archivo queda intacto ante salida invÃ¡lida. Esto mejora reproducibilidad, pero no autoriza inferir precisiÃ³n de campo ni reemplaza el ledger de eventos independiente.

TambiÃ©n se preparÃ³ `backend/tests/test_mqtt_broker_integration.py` para TLS local, ACL, QoS 1 y redelivery despuÃ©s de commit con respuesta perdida. En esta ejecuciÃ³n el test queda omitido: el instalador oficial descargado no dejÃ³ `mosquitto.exe` ni `mosquitto_passwd.exe`; la invocaciÃ³n se detuvo y no quedÃ³ servicio/proceso Mosquitto activo. Tras el cambio, la regresiÃ³n backend completa dio **155 passed, 38 skipped, 2 warnings**; PostgreSQL-wire/PGlite dio **9 passed, 1 skipped**; el verificador estructural de contratos dio **66 operaciones, 44 esquemas y 1.151 comprobaciones**. `git diff --check` terminÃ³ con cÃ³digo 0; Git informÃ³ solamente normalizaciÃ³n LF/CRLF de archivos ya modificados.

### RegresiÃ³n ampliada de clientes â€” 10 de octubre de 2026

Con `npm_config_cache`, `TEMP` y `TMP` redirigidos a D: para no depender del volumen C: lleno: Android `npm test` **18/18**; SQL consolidado `database/supabase/tests` **OK** (esquema 001â€“009, upgrades 006â†’007â†’008â†’009, rollback de versiÃ³n incorrecta y preflight de roles de solo lectura). Cuatro scripts web (`analytics`, `brand`, `demo`, `smoke`) pasan; dashboard Chrome pasa con Axe/estados seleccionados y landing Chrome pasa en escritorio/mÃ³vil. La falta de espacio de C: sÃ³lo afectÃ³ el primer intento; las repeticiones con temporales en D: finalizaron correctamente.

## CorrecciÃ³n de censura temporal en mÃ©tricas de eventos â€” 10 de octubre de 2026

La evaluaciÃ³n ahora etiqueta como borde izquierdo los eventos sin ventana completa previa y no los convierte en FN; las alertas que los explican quedan aparte, sin sumarse como FP. Las alertas sin seguimiento completo posterior quedan censuradas a la derecha y fuera de precision/tasa de falsas alertas. El matching exige intervalo de cobertura continuo compartido y prioriza eventos evaluables antes de asociar alertas a eventos censurados. Fixtures cubren evento al inicio, alerta al final, mÃºltiples eventos y hueco entre intervalos. `test_event_evaluation.py` + CLI: **8/8**. Esto elimina sesgos de exposiciÃ³n en el cÃ¡lculo, pero no sustituye un ledger independiente/completo ni representa evidencia de campo.

La suite backend completa, despuÃ©s de la correcciÃ³n: **157 passed, 38 skipped, 2 warnings**. Las pruebas omitidas permanecen sujetas a servicios externos o configuraciÃ³n opcional; los avisos son deprecaciones de Starlette/httpx/AnyIO.

## CAP-19 â€” copia PostgreSQL y restauraciÃ³n aislada â€” 10 de octubre de 2026

El README distinguÃ­a PostgreSQL/Supabase como arquitectura actual pero su procedimiento de respaldo era MySQL histÃ³rico. Se agregaron `database/Backup-Postgres.ps1` (pg_dump custom, no sobrescritura, manifest SHA-256/bytes, TLS `verify-full` salvo loopback) y `database/Restore-PostgresBackup.ps1` (verifica manifiesto, sÃ³lo loopback, destino vacÃ­o `hidrico_luna_test_*`, pg_restore sin limpiar objetos). Ensayo con PostgreSQL 17.11 temporal: copiÃ³ una tabla de dos filas, restaurÃ³ en otra base y comprobÃ³ ambas filas; aÃ±adiÃ³ un byte al dump y verificÃ³ rechazo por hash; probÃ³ rechazo de funciÃ³n preexistente, base origen como destino y downgrade TLS remoto. Resultado OK; clÃºster temporal apagado. La herramienta no cifra dumps ni incluye roles/ACL, por lo que el backup cifrado fuera del host, la recuperaciÃ³n gestionada y RPO/RTO permanecen pendientes.

## CAP-02 â€” auditorÃ­a del ciclo de baja â€” 10 de octubre de 2026

La revisiÃ³n actual confirmÃ³ que identidad no expone solicitud de eliminaciÃ³n y que las relaciones `usuarios`â†’membresÃ­as, auditorÃ­a, feedback, notificaciones, sesiones y Ã³rdenes/configuraciÃ³n usan restricciones que impiden una purga fÃ­sica simple. `usuarios.activo` no registra por sÃ­ mismo fecha/estado de baja. No es seguro improvisar un endpoint que borre o anonimice mientras no se decida propiedad de recursos de organizaciones, preservaciÃ³n de evidencia auditada por un aÃ±o, actor retenido/anÃ³nimo, autorizaciÃ³n de purga y excepciones de deuda/investigaciÃ³n/obligaciÃ³n legal. Se dejÃ³ el bloqueo con entradas mÃ­nimas y CAP-02 abierta; no se accediÃ³ a cuentas reales.

## CAP-06 â€” flujo mÃ³vil de vinculaciÃ³n QR â€” 10 de octubre de 2026

Se agrego `expo-camera ~15.0.16` (compatible con Expo SDK 51), pestana Android de vinculacion y parser que acepta exclusivamente JSON v1 `{schema_version, uid, codigo_activacion}` con UID canonico y token URL-safe de al menos 32 caracteres. El cliente lista instalaciones autorizadas, pide camara bajo accion explicita, llama el endpoint autenticado existente y no persiste el secreto. `backend/app/provision.py` emite el mismo payload JSON de activacion de un solo uso para codificarlo por canal seguro. Las pruebas moviles pasan **23/23** y las de provision **4/4**. `npx expo export --platform android` empaqueta 715 modulos; prebuild y `assembleRelease` terminan correctamente. APK en [mobile/dist/yaku-insight-pilot.apk](../mobile/dist/yaku-insight-pilot.apk), 84.154.849 bytes, SHA-256 `9B7BB921A6078C3DA652A151B631A40B0A4D2AE1171A0AC1859410ECEAE082AC`. Firma debug verificada; `zipalign` pasa. `aapt` confirma CAMERA y ausencia de RECORD_AUDIO. Sin dispositivo/emulador, no se ha probado escaneo fisico ni API staging; el CLI produce JSON, falta codificarlo y probarlo con hardware.

La instalaciÃ³n npm tambiÃ©n revelÃ³ **70 vulnerabilidades** en el Ã¡rbol Expo 51 (42 high, 2 critical; audit completo). No se aplicÃ³ `npm audit fix --force` porque propone saltos mayores de Expo/React Native que requieren una actualizaciÃ³n coordinada, build y regresiÃ³n separados; el hallazgo queda visible en bloqueos.

### CAP-10 â€” trazabilidad de calibraciones (2026-10-10)

Nuevas calibraciones exigen metodo, patron y fecha proxima; el servidor guarda responsable y fecha de registro, audita los metadatos y versiona la traza dentro de parametros JSONB. El estado es `registrada_no_verificada`, no aprobacion metrologica: aun se necesita patron certificado y contraste en banco/campo. Chrome verifica captura de campos, contrato y accesibilidad; PGlite comprueba persistencia, actor, auditoria, fecha valida y rechazo de metadatos ausentes/fecha proxima invalida. El cambio tambien reparo la consulta de solapamiento PostgreSQL que daba 503 con parametros `NULL`.

OpenAPI completo regenerado desde FastAPI: 66 operaciones/44 esquemas; IoT se toma del JSON Schema compartido para conservar validaciones condicionales que Pydantic custom validators no proyectan automaticamente. Verificador: 1.151 checks; pruebas contractuales Python 8/8.

### CAP-15 â€” trazabilidad de cotizaciÃ³n y predicciÃ³n (2026-10-10)

La API de cotizaciÃ³n por contrato ya no acepta un volumen pronosticado escrito por el cliente: la predicciÃ³n disponible se calcula por sensor/punto y horizonte, sin serie contractual alineada al ciclo ni regla que evite doble conteo. El endpoint rechaza ese dato con validaciÃ³n explÃ­cita. Las cotizaciones actuales se etiquetan como `escenario_no_verificado` y declaran que el volumen medido fue ingresado por el solicitante y no verificado contra medidor; no deben interpretarse como lectura facturada. Para habilitar cotizaciÃ³n predictiva se requiere una serie horaria autorizada por contrato, ciclo y origen, con deduplicaciÃ³n de puntos y una ejecuciÃ³n persistida que cubra el horizonte necesario. Tarifas: 8/8 pruebas; contratos + tarifas: 16/16; verificador: 1.151 checks y OpenAPI 66 operaciones/44 esquemas.

### CAP-18 â€” guard de esquema del worker periÃ³dico (2026-10-10)

Se corrigiÃ³ el mensaje de incompatibilidad de esquema en `analytics/scheduled.py`: el worker exige 009 y ahora comunica el mismo requisito que valida (antes decÃ­a 008). La versiÃ³n requerida se centraliza y tiene regresiÃ³n unitaria para aceptar 009 y rechazar 008. La ejecuciÃ³n del proceso en Railway/Supabase y la recuperaciÃ³n operativa siguen sin verificarse porque no se conectÃ³ un entorno externo.

El CLI del worker ahora captura SIGTERM/SIGINT y termina limpiamente entre pasadas; emite una lÃ­nea JSON por pasada con inicio UTC, duraciÃ³n y estado, y no imprime excepciones que podrÃ­an incluir SQL o secretos. La baterÃ­a del worker/guard pasÃ³ 6/6; el grupo de analÃ­tica, tarifas y contratos pasÃ³ 45/45. Se comprobaron logs saneados y parada solicitada entre ciclos; no se iniciÃ³ ningÃºn proceso persistente ni se conectÃ³ a un destino externo.

### CAP-17 â€” demo dentro de la sesiÃ³n normal (2026-10-10)

Se retirÃ³ el acceso pÃºblico a la pantalla de cifras fijas. `/demo`, `/demo.html` y `/web/demo.html` redirigen al dashboard normal con `origen=simulado`; el origen se conserva durante login, aparece en el selector autenticado y se envÃ­a a la API usando la misma instalaciÃ³n autorizada. Los resultados muestran aviso de solo lectura y fuente simulada. Los fixtures existentes permanecen offline. Pruebas backend verifican las tres redirecciones; Chrome verifica cambio de origen y login/ruta. CAP-17 no se acepta aÃºn: falta provisionar cuenta/organizaciÃ³n designada, cargar cuatro equipos virtuales de forma idempotente y crear/retirar sus datos con dry-run, con historial de seis semanas.

### AclaraciÃ³n de verificaciÃ³n web

Una entrada anterior de esta bitÃ¡cora registrÃ³ `landing-browser.cjs` fallando por una aserciÃ³n de escritorio. La ejecuciÃ³n actual pasa en Chrome; se conserva el registro como checkpoint histÃ³rico, no como estado presente. En esta iteraciÃ³n los seis scripts web pasaron despuÃ©s de actualizar la expectativa de demo autenticada; `smoke.cjs` detectÃ³ primero el cambio de rÃ³tulo `FUENTE REAL`, se actualizÃ³ la prueba y luego pasÃ³.

## RegresiÃ³n integral tras modo de demo autenticado (2026-10-10)

Suite backend: **142 passed, 36 skipped, 2 warnings**. IntegraciÃ³n PostgreSQL-wire/PGlite: **9/9**. Web: `analytics`, `brand`, `demo`, `smoke`, `dashboard-browser` y `landing-browser` pasan; el Ãºltimo se ejecutÃ³ con `TEMP`/`TMP` en D: porque C: estaba sin espacio libre. Verificador de contratos: 66 operaciones, 44 esquemas y 1.151 comprobaciones. Esto no acredita Supabase/RLS/TLS, despliegue, hardware, cuenta de demo, carga de cuatro equipos ni ciencia de datos con etiquetas reales.

### CAP-18 â€” worker probado contra PostgreSQL nativo (2026-10-10)

Se aÃ±adiÃ³ una prueba de integraciÃ³n del worker que siembra 150 agregados horarios `real`, ejecuta dos pasadas con la misma hora de corte y comprueba pronÃ³stico/alertas persistidos y una sola ejecuciÃ³n idempotente. PasÃ³ en PostgreSQL 17.11 de loopback, esquema 009, base desechable `hidrico_luna_test_worker_native_20261010`; el servidor quedÃ³ detenido. PGlite omite expresamente este caso porque sÃ³lo multiplexa una conexiÃ³n, mientras que el lock asesorio requiere mantener una sesiÃ³n y procesar en otra. RegresiÃ³n actual: backend **142 passed / 37 skipped / 2 warnings**; PostgreSQL-wire/PGlite **9 passed / 1 skipped**. Esto comprueba SQL y ejecuciÃ³n local, no la supervisiÃ³n real en Railway/Supabase ni monitorizaciÃ³n productiva.

## Regresion integral tras trazabilidad de calibracion (2026-10-10)

Backend con `EXPECTED_SCHEMA_VERSION=009`: **135 passed, 36 skipped, 2 warnings**. El resultado inicial de una repeticion en C: fallo por disco lleno al escribir un JSONL temporal; no fue defecto del producto. Repeticion completa identica redirigiendo `TEMP`, `TMP` y `pytest --basetemp` a D: paso. PGlite/PostgreSQL-wire: **9/9**. Web: seis scripts pasan, incluidos Chrome dashboard/landing y Axe WCAG en configuracion. Contratos: OpenAPI 66 operaciones/44 esquemas, 1.151 checks estructurales y 8 tests Python. SQL schema 001-009 y upgrades pasan. El aviso de cronologia `git diff --check` solo corresponde a conversion LF/CRLF.


## CAP-09 â€” base compilable de firmware (2026-10-10)

Se creÃ³ hardware/firmware con PlatformIO para ESP32-S3 DevKitC-1. El build produjo `firmware.bin` correctamente con Espressif32 7.1.3 y Arduino-ESP32 2.0.17. La base exige UID, credenciales Wi-Fi/MQTT y CA PEM no vacÃ­os, verifica la CA TLS y forma telemetrÃ­a compatible con contracts/iot-v1.schema.json; mantiene las cinco medidas en sin_dato, sin simular datos.

Esto aÃºn no satisface CAP-09: PubSubClient publica QoS 0, la secuencia vive sÃ³lo en RAM, no hay persistencia/cola, ACK de aplicaciÃ³n, drivers, hora confiable, OTA firmada o rollback. No se flasheÃ³ placa, el receptor MQTT backend aÃºn no estaba implementado en ese checkpoint y el firmware tampoco se probÃ³ contra broker. El Ã¡rea de trabajo sigue sin fixture fÃ­sico; no se habilitan actuadores. Ver [hardware/firmware/README.md](../hardware/firmware/README.md).


## CAP-13 â€” filtro preregistrado de promociÃ³n predictiva (2026-10-10)

El motor de pronÃ³stico ahora conserva el promedio horario salvo que la tendencia supere todas estas condiciones frente al baseline: al menos 24 orÃ­genes, reducciÃ³n de MAE igual o superior a 10% y sesgo absoluto normalizado no mayor a 10%. La API expone mejora, sesgo, tamaÃ±o de muestra y decisiÃ³n de filtro; web y Android presentan al usuario la decisiÃ³n y las mÃ©tricas candidatas con aviso de que no validan campo. Tres horizontes prueban que una tendencia perfecta sÃ­ supera la puerta; pruebas adicionales verifican retenciÃ³n del baseline por muestra escasa o falta de mejora. El filtro es una regla operativa conservadora: sus ventanas se solapan y no se cuentan como observaciones independientes; no calibra bandas ni sustituye prueba purgada con datos reales.


## CAP-09 â€” QoS 1 y recibo de aplicaciÃ³n correlacionado (2026-10-10)

Se sustituyÃ³ PubSubClient (QoS 0) por el cliente MQTT de ESP-IDF incluido en Arduino-ESP32. El firmware fija MQTT 3.1.1, valida CA TLS, publica QoS 1 y usa los tÃ³picos contractuales hidrico/v1/dispositivos/<UID>/telemetria y /recepcion. Mantiene un sobre en vuelo en RAM, lo reintenta intacto cada 30 s y sÃ³lo lo libera si respuesta persistido/duplicado coincide en UID, boot_id y secuencia; PUBACK del broker no libera el mensaje. Build ESP32-S3 N8 pasa.

LÃ­mites: no se probÃ³ contra broker ni equipo, el puente backend todavÃ­a no se ha validado contra broker y el sobre/contador se pierden al reiniciar. No hay microSD/cola circular, drivers, calibraciÃ³n, gestiÃ³n de rechazo permanente ni OTA. Por eso CAP-09 continÃºa abierta; ver [hardware/firmware/README.md](../hardware/firmware/README.md).


## CAP-08 â€” puente de ingesta MQTT (2026-10-10)

Se agregÃ³ `backend/app/services/iot_mqtt.py` y el worker `backend/scripts/run_mqtt_ingress.py`, con Paho MQTT 2.1.0. Suscribe sÃ³lo telemetrÃ­a/estado QoS 1; valida tÃ³pico, UID y tipo; usa bearer individual de un mapa secreto externo para llamar el endpoint autenticado existente; valida el ACK de aplicaciÃ³n; publica persistido/duplicado o rechazo sanitizado en el tÃ³pico contractual; confirma el mensaje recibido al broker sÃ³lo cuando el recibo QoS 1 fue confirmado. Errores HTTP transitorios quedan sin ACK para redelivery idempotente. Suite `test_iot_mqtt.py`: 10 pruebas; Paho manual ACK verificado por API. RegresiÃ³n backend completa: 154 aprobadas, 37 omitidas, 2 avisos.

No hay broker disponible/configurado, credenciales de dispositivos en vault ni integraciÃ³n real MQTT/TLS/ACL; no se declara cierre CAP-08. GuÃ­a de despliegue: [INGRESO_MQTT.md](INGRESO_MQTT.md).


## Accesibilidad web publica - 10 de octubre de 2026

Se agrego `web/tests/public-accessibility.cjs`, que sirve los archivos localmente y audita con axe-core WCAG 2.1 A/AA en siete rutas publicas de Chrome headless. La primera ejecucion encontro contraste insuficiente y nombres accesibles inconsistentes en el login, ademas de roles/nombres en la pagina de historia. Se corrigieron. Comando verificado: `$env:TEMP='D:\temp'; $env:TMP='D:\temp'; node web/tests/public-accessibility.cjs`; pasan las siete rutas en escritorio (1440x900) y movil (390x844), 14 estados en total, sin overflow horizontal ni violaciones Axe. La primera reejecucion encontro el volumen C: sin espacio para Chrome; la suite se ejecuto con temporales en D:. Esto amplia la evidencia de CAP-05; no sustituye pruebas con lectores de pantalla ni QA exhaustivo de todas las interacciones.


## Revalidacion global y entregable de estado - 10 de octubre de 2026

Se repitio backend: 158 aprobadas, 38 omitidas y 2 advertencias; la suite movil: 23/23; las seis pruebas web existentes y `public-accessibility.cjs`: todas pasan; el verificador de contratos: 66 operaciones, 44 esquemas y 1.151 comprobaciones. El primer intento de `npm test` fallo antes de comenzar por ENOSPC en C:; repetir con temporales y cache npm en D: paso 23/23. Los 38 tests omitidos requieren servicios de integracion y no se cuentan como aprobados. Se creo [`INFORME_ESTADO_PILOTO.md`](INFORME_ESTADO_PILOTO.md) con el corte de evidencia, artefacto APK, limites cientificos y bloqueos; CAP-21 mejora pero sigue abierta por manuales, presentacion, integracion y campo.

Entrega de presentacion PPTX: permanece pendiente. La skill Presentations requiere `load_workspace_dependencies` y `@oai/artifact-tool`; la funcion de carga no esta disponible entre las herramientas de esta sesion, `RUNTIME_NODE_MODULES` no esta configurado y la cache local de la skill no contiene el paquete. No se instalo una alternativa ni se genero un PPTX sin validacion oficial.


## Android - efecto predictivo visible - 10 de octubre de 2026

Se corrigio la etiqueta temporal del resumen: una hora pronosticada ya no aparece como hora de captura. La tarjeta Android de consumo ahora distingue corte de historia y hora objetivo (hora de Lima), presenta los puntos observados en azul y los pronosticados en rosa con banda verde explicitamente no calibrada; permite recorrer la serie en horizontal y expone cada punto al lector de pantalla. `presentation.js` muestrea hasta seis puntos historicos conservando extremos y mantiene todos los puntos pronosticados. `npm test`: 23/23; `npx expo export --platform android`: 715 modulos; `assembleRelease`: BUILD SUCCESSFUL; apksigner y zipalign pasan; el manifiesto conserva CAMERA y excluye RECORD_AUDIO. APK actualizado: 84.154.849 bytes, SHA-256 `9B7BB921A6078C3DA652A151B631A40B0A4D2AE1171A0AC1859410ECEAE082AC`. El certificado sigue siendo Android Debug y falta probar la visualizacion, lector de pantalla y escaneo en dispositivo Android 11+ con API de staging.




## Auditoria de continuidad - 10 de octubre de 2026

Se repitieron las suites contra el arbol actual: backend pytest -q --basetemp=D:/temp/luna-audit-pytest (158 passed, 38 skipped, 2 warnings); Android npm test (23/23); node contracts/verify-contracts.cjs (66 operaciones, 44 esquemas, 1.151 comprobaciones); y suites web de smoke, marca, analitica, demo, landing, dashboard y accesibilidad publica, terminadas con codigo 0. Los skips del backend siguen dependiendo de integraciones externas y no se contabilizan como aprobados.

El APK distribuible y el APK generado por Gradle coinciden byte a byte: SHA-256 9B7BB921A6078C3DA652A151B631A40B0A4D2AE1171A0AC1859410ECEAE082AC, 84.154.849 bytes. adb no esta disponible en PATH y no se detecto una instancia local en esta comprobacion; continua pendiente aceptar en Android 11+ conectado a API de prueba. No se modifica el estado de aceptacion comercial (0/100) porque las pruebas locales no cierran las filas completas de la matriz.


## Android - cache offline protegida - 10 de octubre de 2026

Se implemento una cache compacta del resumen por usuario, organizacion e instalacion con expo-secure-store. Solo se ofrece ante errores de conectividad o timeout; no se usa para 401, 403 ni errores HTTP de la API. Conserva hasta cinco lecturas validas, tres alertas, tres incidentes, seis puntos historicos y los puntos de pronostico 6/12/24 h. El snapshot se limita a 4.096 bytes y 24 horas; si excede el limite no se guarda. Cerrar sesion o cambiar de cuenta intenta borrar el indice y los snapshots de esa cuenta. La interfaz declara la hora de la ultima sincronizacion y que el modo es de solo lectura.

Pruebas: npm test **33/33**, incluyendo separacion de cuentas/sedes, caducidad, tamano y limpieza; expo export Android incluyo 717 modulos; assembleRelease termino BUILD SUCCESSFUL. El APK actualizado tiene 84.160.448 bytes y SHA-256 D8498FC3578D70E179EC63D61F4ED0DEA91168FD7DBD3E474AAB3B8183BA1019; apksigner, zipalign y manifiesto verificados (CAMERA presente, RECORD_AUDIO ausente). Sigue pendiente verificar SecureStore, inicio sin red, caducidad, cambio de usuario y lector de pantalla en dispositivo Android 11+ con API de prueba. La cache ayuda a la continuidad visual; no confirma permisos remotos revocados ni estado actual del equipo durante la desconexion.

## Web - autenticacion bilingue y mensajes dinamicos - 10 de octubre de 2026

Se habilito el selector de idioma persistente en registro, recuperacion, restablecimiento y verificacion de correo. Se traduce el contenido visible, titulos, etiquetas/atributos y estados dinamicos; se corrigio translateTree para procesar nodos de texto agregados por el formulario. La prueba de Chrome verifica cada titulo en ambos idiomas, mensaje vivo traducido y retorno a espanol. La auditoria Axe WCAG 2.1 A/AA pasa en desktop y movil para los cuatro flujos en ES y EN; junto con las otras rutas, public-accessibility reporta 22 estados publicos sin overflow. Tambien pasan las suites Chrome dashboard y landing, smoke, marca y analitica.

La web publica landing, historia y como-funciona siguen solo en espanol; por eso CAP-05 permanece parcial. No se cuenta este cambio como aceptacion de capacidades ni como traduccion exhaustiva.

### Firmware HidroSense - cola durable microSD - 10 de octubre de 2026

Se integro una cola FIFO JSONL durable por SPI en la microSD del ESP32-S3. El firmware encola cada 10 s, limita a 60.480 mensajes/256 MiB, transmite FIFO, reintenta el mismo sobre y lo elimina solo con ACK de aplicacion correlacionado por UID, boot_id y secuencia. El payload se agrega a JSONL incluso sin Wi-Fi; un cursor durable con respaldo avanza solo ante ACK y evita reescribir el backlog por cada muestra. La cola se compacta con temporal/respaldo al consumir al menos 1 MiB y mas de la mitad del archivo; cola llena o tarjeta ausente no habilitan transporte volatile. Una cabecera truncada/corrupta bloquea nuevas escrituras y envios (fail-closed). PlatformIO Core 6.1.18 / Espressif32 7.1.3: build SUCCESS para ESP32-S3 DevKitC-1 N8 (333.241 B flash, 19.164 B RAM; firmware.bin 333.600 bytes; SHA-256 33F725E9B8650C719100CF3C0277A6063DD7AFD2BE61FF7A3E7F1239CBFC937E). Se configuro PLATFORMIO_CORE_DIR y TEMP/TMP en D: por falta de espacio en C:. Sin placa/microSD no se aceptan cortes, corrupcion, desgaste ni entrega MQTT extremo a extremo; CAP-09 sigue abierta.

## Corrección de consumo ante cambio de calibración — 10 de octubre de 2026

Se corrigió `analytics/features.py`: no integra deltas entre calibraciones distintas, incluida la transición entre referencia ausente y presente. La hora que pierde un intervalo no se presenta con cobertura completa; los intervalos posteriores estables se recuperan normalmente. Se incrementó la versión de cálculo a `deltas-v2`. Las lecturas históricas sin referencia en ambos extremos conservan el comportamiento previo; esto no certifica su calibración física.

Verificación: `EXPECTED_SCHEMA_VERSION=009`, TEMP/TMP en D:, `python -m pytest tests/test_counter_calibration.py tests/test_analytics.py tests/test_processing.py -q -p no:cacheprovider`: **46 aprobadas, 2 advertencias de deprecación**. Cuatro regresiones nuevas cubren cambio de ID, alta/baja de referencia y cambio intrahorario. No se reescribieron resultados históricos persistidos. El hallazgo 6 del diagnóstico queda corregido en código para nuevas derivaciones; la disponibilidad temporal online, firmware y aceptación física siguen pendientes. Siguiente acción: conservar y filtrar disponibilidad por origen en la ruta analítica online.

## Disponibilidad temporal online — 10 de octubre de 2026

La consulta analítica ahora conserva `available_at` y filtra mensajes por `recibido_en <= hasta`, y agregados por `actualizado_en <= hasta`. Los consumos derivados propagan la máxima disponibilidad de sus lecturas contribuyentes. El motor descarta filas posteriores al corte y, en cada origen de backtest, admite solamente horas cuyos contribuyentes estaban disponibles; conserva un sufijo continuo de al menos 48 horas y exige la última hora del origen. Una carga masiva tardía no puede generar una validación retrospectiva ficticia. No se interpolan los huecos ni se reconstruyen parcialmente buckets tardíos.

Verificación: 53 pruebas aprobadas de availability, calibración, analytics, processing y scheduled; además 1 prueba de integración PGlite aprobada con ingesta HTTP y consulta antes/después de la recepción. Dos advertencias de deprecación en ambas ejecuciones. Configuración de prueba: EXPECTED_SCHEMA_VERSION=009, TEMP/TMP en D:, HIDRICO_TEST_PGLITE=1 únicamente para integración. No se usó producción.

Límites: los agregados mutables sólo conservan su versión actual; el filtro por actualizado_en es conservador y no recupera versiones históricas. Los adaptadores históricos sin available_at mantienen compatibilidad usando cierre de hora como disponibilidad supuesta; no deben emplearse como evidencia as-of real. La prueba de integración verifica lecturas; falta extender evidencia de integración a actualización de agregados y al worker completo. No se recalcularon ejecuciones persistidas. Pendientes siguientes: revisar esos casos de integración y después las transiciones de persistencia/ACK del firmware. No se acepta CAP-13 ni el piloto con estas pruebas.

## Integración de disponibilidad de agregados — 10 de octubre de 2026

Se amplió `test_postgresql_wire.py` con un ensayo real de SQL en PGlite: 150 agregados con disponibilidad de cierre explícita producen pronósticos mediante `process_installation`; repetir el mismo corte conserva una única ejecución persistida. Un UPDATE de volumen ejecuta el trigger `tr_consumo_actualizado`; el corte anterior excluye la versión nueva y el corte posterior la incluye junto con su fecha de actualización. No se inventa la versión antigua eliminada. También se repitió el ensayo de ingesta con recepción tardía.

Resultado: **2 aprobadas, 10 deseleccionadas, 2 advertencias de deprecación**. Comando: `python -m pytest backend/tests/test_postgresql_wire.py -k 'aggregate_revisions or analytics_excludes_reading' -q -p no:cacheprovider`, con EXPECTED_SCHEMA_VERSION=009, HIDRICO_TEST_PGLITE=1 y TEMP/TMP en D:. La prueba nativa existente ahora declara explícitamente que su fixture histórico estuvo disponible al cierre de cada hora; antes insertaba con hora actual y ya no representaba un historial oportuno bajo la consulta corregida. Esa prueba nativa no se ejecutó en este incremento.

Alcance: consulta SQL, trigger, cálculo por instalación, persistencia e idempotencia en entorno aislado; no verifica exclusión mutua entre procesos del `run_once`, ni instalación física. CAP-12/13/14 siguen parciales; no cambia el denominador ni la aceptación del piloto. Siguiente trabajo: corregir y probar estado de cola, identidad de ACK y recuperación del firmware, conservando el diagnóstico de riesgos hasta disponer de evidencia.

## Correcciones de estado del firmware — 10 de octubre de 2026

Se separó la secuencia de captura de la identidad pendiente: fallar serialización o append no altera el mensaje en vuelo. El callback MQTT sólo encola sobres ACK acotados en FreeRTOS; loop es el único propietario de las Strings pendientes y de la transición de confirmación, y compara cada recibo antes de aplicarlo. El estado de conexión usa atomic. La cola de recibos tiene cuatro elementos; saturarla pierde un recibo y obliga a reintento idempotente, no elimina telemetría.

Antes de avanzar cursor se compara el registro durable con el payload pendiente. Tras guardar el avance, un fallo de mantenimiento devuelve confirmación comprometida y bloquea operación: no conserva una identidad vieja sobre una cabecera nueva. loop verifica spoolReady/spoolBlocked y la cola de ACK antes de iniciar red, y vuelve a comprobar bloqueo tras captura y confirmación. Lecturas de registros y cursor ahora tienen límite de longitud y exigen newline. Se verifica longitud y lectura posterior del cursor temporal; el arranque exige que el offset esté en un límite de registro.

La compilación normal PlatformIO pasó (333.453 bytes flash antes de añadir el entorno compile-check). Se añadió un entorno separado `compile-check` con valores ficticios no secretos para incluir las rutas de red en el enlace; no es imagen de despliegue. La compilación predeterminada sigue siendo esp32-s3-devkitc-1.

Este incremento no acredita recuperación ante cortes ni pruebas de comportamiento: faltan inyección de fallos, metadatos de cursor con checksum/generación, revisar transacciones de compactación y medir bloqueo de captura. La tarjeta, sensores y broker físicos siguen sin validar. Mantener CAP-09 parcial y no confundir compilación con durabilidad. Siguiente acción: extraer un adaptador de almacenamiento para ensayar transiciones reales del código con fallos antes/después de cada persistencia, incluido ACK duplicado y cola llena.

Resultado compile-check: SUCCESS, 899.521 bytes flash y 45.596 bytes RAM. Sólo compilación/enlace con configuración ficticia; no se ejecutó ni flasheó. El tamaño superior al build sin provisión confirma que el enlace incluye más rutas de operación, sin demostrar su funcionamiento.

