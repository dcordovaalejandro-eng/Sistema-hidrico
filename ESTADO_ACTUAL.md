# Estado actual — Yaku Insight / HidroSense

Fecha de verificación: **2026-10-06**  
Referencia de objetivo: [`PLAN_DE_ACCION.md`](PLAN_DE_ACCION.md)

Este documento describe lo que el repositorio y el despliegue hacen ahora. No
confunde código, contrato, interfaz o simulación con una capacidad validada en
campo.

## Resumen ejecutivo

El sistema cuenta con un backend FastAPI amplio, base PostgreSQL/Supabase,
autenticación, administración del modelo anterior, ingesta HTTP, analítica,
estimaciones tarifarias y una web conectada. El despliegue actual en Railway
responde y la web pública carga.

Todavía **no es el piloto funcional definido en el plan maestro**. Las principales
brechas son: modelo definitivo de roles globales, reconstrucción web, aplicación
móvil conectada en todas sus pantallas, MQTT, hardware/firmware real, cinco
sensores, válvula/bomba, push, cuatro idiomas comerciales, homelab y validación de
campo.

## Evidencia verificada en esta revisión

- Backend: **96 pruebas aprobadas, 27 omitidas y 2 advertencias**.
- Las 27 omitidas corresponden principalmente a integraciones que requieren bases
  o servicios externos; por eso el resultado no certifica Supabase, hardware ni
  producción completa.
- Web: pasaron las pruebas de smoke, marca, analítica y navegador para landing y
  dashboard.
- Despliegue Railway comprobado por HTTP:
  - `/health/live`: 200;
  - `/`: 200, título `Yaku Insight | Water Intelligence System`;
  - `/recuperar-password.html`: 200.
- No se realizó escritura, creación de usuarios, envío de correo ni acción sobre
  hardware durante esta verificación.

## Capacidades que existen ahora

### Backend y API

- FastAPI con configuración por variables de entorno.
- Conexión objetivo actual a PostgreSQL/Supabase mediante SQLAlchemy/Psycopg.
- Diagnósticos de proceso vivo y disponibilidad de base/esquema.
- Manejo centralizado de errores, temporización y cabeceras de seguridad/caché.
- OpenAPI generado por la aplicación y contratos versionados en `contracts/`.

### Autenticación y cuenta

- Registro por correo y contraseña.
- Login web con cookies seguras y login Android con tokens.
- Renovación, logout, perfil y cambio de contraseña.
- Solicitud/verificación de correo y solicitud/confirmación de recuperación.
- Sesiones revocables y política de contraseña.

Limitación: el modelo implementado todavía se apoya en organizaciones,
membresías y roles por membresía. No representa aún el modelo definitivo de
superadministrador, administrador y usuario doméstico/organización.

### Administración implementada

- Creación y consulta de organizaciones e instalaciones del modelo vigente.
- Consulta y cambio de miembros/roles del modelo vigente.
- Invitaciones con aceptación y revocación.
- Vinculación y desvinculación de dispositivos provisionados.
- Consulta de dispositivos y sensores.
- Registro y consulta de calibraciones.
- Configuraciones operativas por instalación.

Limitaciones:

- no existe todavía el panel definitivo de superadministrador;
- no están aplicados los planes Base, Hogar Plus y Organización;
- no existe la purga auditada de fin de mes;
- no se ha migrado a múltiples casas/sedes bajo el nuevo modelo global;
- la vinculación segura definitiva por QR/serial sigue por adaptar.

### Telemetría

- Existe ingesta HTTP en `POST /api/v1/iot/mensajes`.
- Valida contrato, dispositivo, sensores, magnitudes, unidades, timestamps y
  rangos según el modelo implementado.
- Deduplica mediante identificadores de arranque/secuencia.
- Distingue procedencia real y simulada.
- Existen contratos y ejemplos válidos, inválidos, duplicados y rechazados.
- Existe un generador reproducible de datos simulados.

Limitaciones:

- MQTT/Mosquitto no está integrado como flujo operativo;
- no existe firmware HidroSense en el repositorio;
- no existe buffer físico offline ni sincronización probada desde ESP32;
- no se han integrado ni validado en campo caudal, nivel, presión, pH y turbidez;
- no existe OTA segura.

### Analítica

- Agregaciones y procesamiento reproducible de series.
- Patrones por punto de medición.
- Reglas explicables para consumo elevado, nocturno y continuo.
- Pronósticos de 6, 12 y 24 horas cuando hay historia suficiente.
- Bandas de incertidumbre y evaluación MAE/RMSE en herramientas offline.
- Alertas predictivas, incidentes, historial y notificaciones internas.
- Ejecución analítica manual y ejecutor separado programable.
- Endpoint consolidado `/api/v1/analytics/overview`.

Limitaciones:

- los modelos no están validados con seis a ocho semanas de datos físicos;
- las probabilidades son heurísticas, no calibradas;
- no existe evidencia de 90 % de acierto en campo;
- la ejecución periódica debe configurarse como proceso supervisado;
- no hay monitoreo de deriva operativo.

### Costos y tarifas

- Existe calculadora manual de tarifas.
- Existe estimación por contrato con tarifas versionadas y desglose.
- Se separa volumen medido y volumen futuro declarado.
- Se preservan moneda, fuente y supuestos.

Limitaciones:

- no hay tarifas oficiales cargadas y verificadas;
- no existe carga de recibos por el cliente;
- no existe conciliación recibo–medición;
- no se generan recibos oficiales;
- planes, pagos y facturación de suscripción no están implementados.

### Web

- Landing, login, recuperación y restablecimiento.
- Dashboard conectado a la API, sin inventar valores cuando faltan datos.
- Resumen analítico, gráficas, filtros y alertas.
- Configuración de cuenta, organizaciones, instalaciones e inventario del modelo
  actual.
- Invitaciones, calibraciones y configuración operativa.
- Diseño responsivo probado en Chrome y cabeceras para servir web/API desde el
  mismo origen.
- Existe una demostración pública separada y etiquetada como simulada.

Limitaciones frente al plan nuevo:

- está desarrollada principalmente en HTML/CSS/JavaScript y debe reconstruirse;
- no tiene todavía el selector definitivo de múltiples casas/sedes;
- no ofrece los paneles globales definitivos;
- no tiene internacionalización completa español/inglés;
- no tiene cuatro idiomas comerciales;
- el modo oscuro y la matriz final de pantallas están pendientes;
- la demo separada debe migrar al flujo normal de cuentas.

### Aplicación móvil

- Proyecto React Native/Expo existente.
- Login conectado al endpoint Android.
- Persistencia local de sesión.
- Navegación básica: Resumen, Alertas y Perfil.
- Base visual ejecutable y datos demo reutilizables.

Limitación crítica: después del login, Resumen y Alertas siguen usando datos demo
o snapshots locales; no consultan las mediciones, analítica ni alertas reales del
usuario. Tampoco existen todavía administración completa, múltiples sedes, QR,
push, caché offline formal, control de actuadores ni APK final validado.

### Hardware y actuadores

Estado actual: **diseño v0.1 documentado; no ensamblado ni validado**.

- existe arquitectura, BOM provisional, cableado, ficha de instalación y plan de
  pruebas en `hardware/`;
- existen modelos provisionales de controlador y sensores, sujetos al levantamiento
  de la instalación;
- sin firmware ESP32 versionado;
- sin integración MQTT real;
- sin electroválvula o bomba controlada;
- sin confirmación física de órdenes;
- sin interbloqueos ni pruebas de pérdida de red/energía;
- sin instalación real documentada.

## Infraestructura actual

- Aplicación web/backend accesible en Railway.
- PostgreSQL/Supabase es el destino documentado actual.
- Cloudflare está previsto como DNS/proxy en la documentación existente.
- El proceso analítico automático necesita un servicio o programador separado.
- SMTP real no está confirmado como configurado y validado.
- Push y WhatsApp no están configurados.
- El homelab definitivo todavía no existe en el repositorio ni está documentado
  como despliegue probado.

## Diferencia respecto del piloto objetivo

| Área | Estado actual | Estado requerido |
|---|---|---|
| Roles | Membresías y roles por organización | Roles globales únicamente |
| Web | Funcional sobre stack actual | Reconstruida, bilingüe, modo oscuro |
| Android | Login real, contenido mayormente demo | Todas las funciones conectadas y APK |
| IoT | HTTP y simulador | MQTT/TLS, firmware, buffer y OTA |
| Sensores | Contratos/datos | Cinco variables validadas en instalación real |
| Actuadores | No implementados | Válvula automática segura y paquete con bomba |
| Alertas | Internas y analíticas | Internas, push y validación de campo |
| Tarifas | Motor sin catálogo oficial | Tarifas verificadas y recibos protegidos |
| Idiomas | Principalmente español | ES/EN piloto; mínimo cuatro comercial |
| Infraestructura | Railway/Supabase | Homelab permanente, monitoreado y respaldado |
| Evidencia | Pruebas locales/web | Campo, carga, seguridad, restauración y evaluación |

## Próximo bloque recomendado

1. Aprobar el plan maestro y la matriz ponderada del 80 %.
2. Diseñar la migración segura hacia roles globales y múltiples sedes.
3. Definir el inventario exacto de pantallas y endpoints.
4. Elegir hardware y diseñar las salvaguardas eléctricas/hidráulicas.
5. Reconstruir la web y conectar completamente Android.
6. Implementar MQTT, firmware y banco de pruebas antes de la instalación real.

## Regla de actualización

Actualizar este archivo después de cada bloque aceptado. Mover una función de
“pendiente” a “actual” sólo cuando exista evidencia reproducible: prueba, captura,
métrica, registro de despliegue o acta de ensayo de campo.


## Verificacion actualizada (2026-10-09)

El contenido anterior conserva la fotografia de partida del 6 de octubre. La ejecucion posterior queda registrada en `docs/EJECUCION_LUNA.md`; esta seccion actualiza solo hechos comprobados.

- Esquema esperado por el backend: 007. Suites reportadas en la bitacora: backend 124 aprobadas y 32 omitidas (integraciones externas); suite enfocada PGlite/procesamiento/evaluacion 27 aprobadas; web 6 scripts pasan; Android Node 17/17. Las omisiones no se cuentan como aprobadas.
- Android: APK release universal autocontenido de 63.293.536 bytes, bundle JS dentro, paquete `com.yakuinsight.mobile`, minSdk 23, targetSdk 34; firma y alineacion verificadas. SHA-256 `2DFB10C32D008BB54D4A11AE77628C2980710DD628A22C82A1905F576F6191DB`. Firma de desarrollo. `adb devices -l` no encontro dispositivos, por lo que no se ha instalado ni aceptado fisicamente.
- Prediccion: evaluacion temporal sintetica de seis semanas, 90/90 combinaciones reportadas y seleccion del arbol en 80/90; sin datos calibrados de campo ni promocion probabilistica.
- PostgreSQL 17.11 portable paso 5/5 pruebas de API y la migracion nativa 006->007 en bases locales desechables; no se creo servicio ni se desplego. Supabase gestionado/TLS/RLS y hardware siguen sin validar.
- Sigue pendiente la decision del propietario sobre asignacion y vigencia de planes para organizaciones existentes. No se aplican limites sin esa politica.

La matriz `docs/MATRIZ_CAPACIDADES.md` mantiene 22 capacidades con pesos fijos que suman 100. El avance de aceptacion del piloto permanece en 0/100; la implementacion local parcial no sustituye gates P0 ni aceptacion fisica.

### Actualización comprobada del 9 de octubre de 2026 — esquema 008

La migración 008 separa `sensores.activo` de `sensores.monitoreo_habilitado` y guarda en cada medición el estado de monitoreo al recibirse. La ingesta conserva datos diagnósticos con monitoreo apagado; analítica filtra tanto la configuración vigente como el snapshot de cada lectura. El API requiere confirmación y motivo y audita actor, cambio y motivo. Pruebas de esquema, PGlite y PostgreSQL 17.11 nativo pasan; la suite backend completa registró 124 aprobadas y 33 omitidas. El worker y las comprobaciones de readiness ya requieren esquema 008.

La advertencia y confirmación todavía no están conectadas a una interfaz web/móvil. Queda pendiente probar la migración en MySQL 8 y en Supabase/PostgreSQL gestionado, y no hay sensores físicos calibrados ni instalación de campo. El checkpoint anterior conserva el historial de la versión 007.
### Actualización comprobada del 9 de octubre de 2026 — esquema 009

Además del ciclo de monitoreo incluido en 008, el esquema 009 incorpora `retroalimentacion_alertas` y endpoints append-only para que miembros autorizados clasifiquen incidentes con evidencia. Las etiquetas no alteran el evento original y cada alta queda auditada. PGlite y PostgreSQL nativo verifican la migración 008→009 y siete flujos de integración.

La base de etiquetas aún no cuenta con una interfaz ni con eventos físicos confirmados; no se reportan métricas de clasificación como validadas. Las suites completas deben leerse junto con el último resultado de `docs/EJECUCION_LUNA.md`.
### Actualizacion 10 de octubre de 2026 — interfaz de monitoreo y feedback

La configuracion web administra monitoreo del sensor con confirmacion explicita, motivo, advertencias sobre alcance analitico/operativo y auditoria de backend. Dashboard Chrome verifica el PATCH y el feedback de incidentes; revisiones WCAG del flujo pasan. El estado anterior que describia ambos flujos como sin interfaz queda superado. Aceptacion del piloto sigue 0/100 y las validaciones de datos predictivos reales, campo, MySQL 8 y servicio gestionado siguen abiertas.

### Actualizacion 2026-10-10 — simulador de dispositivo y cola recuperable

Disponible CLI local de HidroSense para el endpoint HTTP autenticado, marcado siempre como origen simulado. Cola SQLite durable, ACK de aplicacion correlacionado, reintento idempotente y proteccion contra HTTP externo sin TLS. Integracion de recuperacion tras respuesta perdida verificada en PGlite: 1 mensaje y 5 mediciones, sin duplicados. MQTT/TLS broker, firmware, microSD real y campo siguen sin implementar/validar.

### Validacion 10 de octubre de 2026 — resultado posterior

La suite backend con esquema 009 queda en 130 aprobadas y 35 omitidas, con dos avisos de deprecacion de TestClient/BlockingPortal. PostgreSQL-wire/PGlite: 8/8. SQL fresh-schema y upgrades hasta 009 pasan. Los seis scripts web de navegador/smoke/analitica pasan. La cobertura adicional solo verifica el simulador HTTP y la API en PGlite; MQTT/TLS, PostgreSQL gestionado y hardware permanecen abiertos.

### Verificacion 2026-10-10 — evaluador de eventos

Suite backend: 135 aprobadas, 35 omitidas y 2 warnings deprecados. El harness PostgreSQL-wire/PGlite completo da 8/8; pruebas CLI/eventos y simulador verifican aparte sus flujos. `git diff --check` pasa; advertencias solo describen que el checkout usa LF y Git puede normalizar CRLF.

### Actualizacion 2026-10-10 — calibracion trazable

Las calibraciones nuevas exigen metodo, patron de referencia y proxima fecha; quedan asociadas al usuario que las registra y guardadas en parametros versionados. El sistema rotula el resultado `registrada_no_verificada` para distinguir entrada digital de contraste metrologico real. El cambio repara ademas una consulta de solapamiento de fechas PostgreSQL que fallaba con fin de vigencia nulo.

Checkpoint de regresion actualizado: backend 135/36/2 warnings; PGlite 9/9; seis suites web, 8 pruebas de contrato OpenAPI y 1.151 checks estructurales pasan. El test completo se ejecuto desde temporales D: porque C: tiene menos de 50 MB libres; no hay falla de test tras mover los temporales. El estado global de CAP-10 es metadatos registrados localmente, sin calibracion fisica aceptada.

### Actualizacion 2026-10-10 - cola durable firmware ESP32-S3

El firmware ahora integra una cola FIFO JSONL en microSD SPI, hasta 60.480 sobres/256 MiB. El envio reintenta el mismo encabezado y la liberacion requiere ACK de aplicacion correlacionado. El archivo compila con PlatformIO para DevKitC-1 N8 (333.241 B flash, 19.164 B RAM; firmware.bin 333.600 bytes, SHA-256 33F725E9B8650C719100CF3C0277A6063DD7AFD2BE61FF7A3E7F1239CBFC937E). Esto supera la limitacion anterior de sobre solo en RAM a nivel de software; no acredita durabilidad fisica, resistencia a cortes/corrupcion ni MQTT operativo porque falta placa, microSD y broker de ensayo. Ver docs/EJECUCION_LUNA.md y hardware/firmware/README.md.
