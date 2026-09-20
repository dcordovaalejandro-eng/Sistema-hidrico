# Hito 3 — Arquitectura técnica

Versión 0.1 · 19 de septiembre de 2026.

Base: [alcance](01_ALCANCE_MVP.md) y [requisitos](02_REQUISITOS_SISTEMA.md). Estado: diseño propuesto, todavía no implementado ni validado. Piloto en casa y universidad, dos personas y un mes. Los parámetros siguientes son valores iniciales de diseño sujetos a pruebas.

## 1. Decisión principal

Construir un backend modular en Python, compartido por la web y Android, con MySQL como fuente operacional. El mismo código de negocio se reutiliza desde la API, el receptor MQTT y un proceso analítico. Se ejecutan como procesos separados para que el procesamiento no detenga las consultas.

Esto permite evolucionar las funciones por módulos sin mantener microservicios independientes ni duplicar autorización, validaciones o cálculos entre clientes. La separación de procesos no introduce APIs internas adicionales: comparten código versionado y acceso controlado a la base.

## 2. Tecnologías y decisiones

| Componente | Decisión propuesta | Motivo y coste |
| --- | --- | --- |
| Web | React + JavaScript | Conserva la decisión del README; administración y visualización responsiva. |
| Android | React Native + JavaScript | Aprovecha conocimientos de React y permite compartir contratos y utilidades. Las pantallas nativas se desarrollan aparte; no se asume reutilización completa de la interfaz. |
| API | FastAPI + Pydantic | Contratos validados y documentación OpenAPI. |
| Persistencia | MySQL 8.4 + SQLAlchemy | Mantiene el SQL existente y permite repositorios y transacciones explícitas. |
| Cambios del esquema | SQL numerado y versionado | Conserva la instalación 001; nuevas necesidades mediante migraciones. No añadir otro sistema de migraciones simultáneamente. |
| Telemetría | ESP32, MQTT y Mosquitto; HTTP para primera integración | Un servicio de ingesta compartido recibe ambos transportes. |
| Analítica | Pandas, NumPy y Scikit-learn | Agregación, reglas, baseline y un modelo sencillo. No instalar frameworks de redes neuronales en el MVP. |
| Despliegue | Docker Compose propuesto, proxy HTTPS y volúmenes persistentes | Facilita reproducir un servidor piloto. Debe comprobarse disponibilidad de Docker en los equipos. |
| Actualización de pantallas | Consultas HTTP cada 5 segundos mientras la pantalla está activa | Punto inicial para probar la meta de 15 segundos; evita mantener conexiones persistentes antes de necesitarlas. |

React Native es una elección nueva propuesta, no una tecnología previamente aprobada ni instalada. Flutter sería una alternativa si el equipo domina Dart; con la información actual se prioriza continuidad con React. Las versiones exactas de librerías y Android mínimo se fijarán y bloquearán al crear los proyectos.

El README menciona WebSocket como opción. Aquí se propone empezar con consultas periódicas; si la prueba de latencia o carga lo exige, evaluar SSE/WebSocket manteniendo los mismos permisos. No se promete tiempo real estricto.

## 3. Diagrama de componentes

```mermaid
flowchart TB
    WEB[Web React] -->|HTTPS| EDGE[Proxy HTTPS]
    APP[Android React Native] -->|HTTPS| EDGE
    EDGE --> API[API FastAPI]
    ESP[ESP32 y sensores] -->|MQTT con TLS| BROKER[Mosquitto]
    SIM[Simulador identificado] -->|HTTP o MQTT| ING[Entradas de telemetría]
    ESP -. HTTP inicial .-> EDGE
    BROKER --> RX[Receptor MQTT]
    RX --> ING
    API --> ING
    API --> CORE[Módulos de negocio compartidos]
    ING --> CORE
    JOB[Proceso analítico y alertas] --> CORE
    CORE --> DB[(MySQL)]
    JOB --> ART[Artefactos y manifiestos de modelos]
    DB --> JOB
```

La web y Android solo acceden a recursos autorizados mediante la API. No conocen credenciales MySQL ni secretos de los dispositivos. El proceso analítico usa datos explícitamente separados por organización, instalación y origen.

## 4. Módulos y responsabilidades

| Módulo | Responsabilidad | Requisitos |
| --- | --- | --- |
| Identidad y sesiones | Registro, autenticación, perfil y revocación | RF-01–03 |
| Organizaciones y acceso | Membresías, roles, invitaciones y aislamiento | RF-04–06, RF-08 |
| Provisionamiento | Inventario previo, activación y vinculación atómica | RF-07 |
| Infraestructura | Instalaciones, reservorios, puntos, sensores y calibraciones | RF-09 |
| Ingesta | Identidad IoT, validación, deduplicación, persistencia y última comunicación | RF-10–12 |
| Datos analíticos | Simulación, agregaciones, cobertura y features | RF-13–14 |
| Consultas | Dashboard, históricos y CSV autorizados | RF-15–16, RF-20 |
| Detección y alertas | Reglas, episodios, atención y trazabilidad | RF-17–18, RF-21 |
| Forecasting | Entrenamiento reproducible e inferencia versionada | RF-19 |
| Extensiones | Tarifas, recomendaciones, push y control de banco | RF-22–25, solo si se incorpora P1 |

Las rutas validan el contrato y delegan en servicios. Los servicios aplican reglas y delimitan transacciones. Los repositorios encapsulan SQL. Ni rutas ni pantallas contienen fórmulas tarifarias, reglas de fuga o lógica de propiedad de equipos.

## 5. Identidad, sesiones y organizaciones

Se propone JWT de acceso con identificador de sesión (`sid`) y vencimiento corto, inicialmente 15 minutos. La sesión persistida debe estar activa en cada petición; la firma del JWT por sí sola no basta. La API consulta además la membresía y rol actuales para que la revocación tenga efecto en la siguiente solicitud.

Una credencial de renovación aleatoria, almacenada mediante hash en servidor, se rota al renovar. Vencimiento absoluto inicial de sesión: siete días. Reutilización de una renovación consumida revoca la sesión; los clientes deben coordinar las renovaciones concurrentes. Logout revoca la sesión; cambio de contraseña revoca todas las sesiones del usuario.

En web, acceso en memoria y renovación en cookie `HttpOnly`, `Secure`, con política `SameSite` y protección CSRF en endpoints que usen cookies. Servir web y API bajo el mismo origen simplifica esta configuración. En Android, renovación mediante almacenamiento protegido respaldado por mecanismos del sistema; no usar almacenamiento de preferencias sin cifrar para secretos. React Native no proporciona por sí solo almacenamiento seguro de credenciales: debe seleccionarse e integrarse una solución compatible. [Documentación de seguridad de React Native](https://reactnative.dev/docs/security).

Para cada recurso, la API resuelve su organización y comprueba membresía activa y permiso. Un `organizacion_id` enviado por el cliente es un filtro solicitado, no una autorización. Consultas, conteos, CSV y cambios comparten esta regla. Se rechazan accesos ajenos sin revelar nombres, seriales ni propietarios.

Para preservar el último administrador, las modificaciones de membresías bloquearán la fila de la organización durante la comprobación y el cambio. Los límites de intentos de login y activación deben tener estado compartido en el servidor, inicialmente persistido en MySQL; no depender de contadores aislados por proceso. Valores iniciales para probar: cinco fallos por cuenta/activación en 15 minutos, complementados por límite por IP y enfriamiento temporal; ajustar evitando bloqueos indefinidos provocados por terceros.

## 6. Incorporación, invitaciones y serial

La regla serial + código de un solo uso continúa pendiente de confirmación. El diseño reserva dos etapas distintas:

1. **Provisionamiento técnico:** registrar serial única, origen y credencial propia de comunicación en un inventario de equipos todavía sin dueño. Emitir activación protegida con vencimiento propuesto de siete días; regenerarla invalida la anterior.
2. **Vinculación:** un administrador autenticado reclama el equipo para una instalación de su organización. La API bloquea el registro de provisionamiento, valida activación y disponibilidad, crea/asocia el dispositivo operativo, consume el código y audita en una misma transacción.

Así se conserva que `dispositivos_iot.instalacion_id` sea obligatorio, sin inventar una instalación comodín que mezcle usuarios. El detalle de tablas y claves se resuelve en el hito 4. La serial pública y la credencial de MQTT son diferentes. Un dispositivo no vinculado no deposita datos en la organización de otro usuario. No se permite transferencia autónoma durante el MVP.

```mermaid
sequenceDiagram
    actor U as Administrador
    participant C as Web o Android
    participant A as API
    participant D as MySQL
    U->>C: Serial y activación
    C->>A: Solicitud autenticada
    A->>D: Comprobar permiso y bloquear equipo
    alt Disponible y código válido
        A->>D: Vincular, consumir código y auditar
        D-->>A: Commit
        A-->>C: Equipo vinculado
    else Inválido o ya reclamado
        A->>D: Cancelar operación
        A-->>C: Error sin datos del propietario
    end
```

Para invitaciones se propone correo verificado y token de un solo uso, con siete días de vigencia. El token se acepta únicamente desde la cuenta autenticada con ese correo verificado. Verificación y recuperación usan un adaptador de correo configurable, pendiente de proveedor. En desarrollo puede usarse un buzón de pruebas; eso no prueba la entrega de correo en el piloto. La recuperación cambia contraseña e invalida sesiones. Este mecanismo complementa la decisión pendiente de identidad del hito 2 y debe aprobarse antes de habilitar invitaciones con usuarios reales.

## 7. Flujo IoT y garantías de entrega

El contrato final corresponde al hito 6. Propuesta de tópicos por identidad inmutable:

```text
hidrico/v1/dispositivos/{uid}/telemetria
```

Otros sufijos: `estado`, `recepcion`, y, solo con control habilitado, `comandos` y `confirmaciones`.

Cada equipo tiene identidad de conexión propia y ACL: publica solo telemetría/estado/confirmaciones de su UID y recibe solo recepción/comandos propios. No se confía en el UID del JSON; el receptor compara tópico autorizado e identidad aprovisionada. El broker no permite conexiones anónimas y usa TLS en el piloto remoto. Mosquitto dispone de mecanismos de autenticación, control de acceso y persistencia que deben configurarse y probarse para la versión instalada. [Configuración oficial de Mosquitto](https://www.mosquitto.org/man/mosquitto-conf-5.html).

Campos mínimos propuestos: `schema_version`, `boot_id`, `secuencia`, `capturado_en`, `reloj_valido` y lecturas por canal con magnitud, valor, calidad y época de contador cuando corresponda. El origen autorizado procede del provisionamiento: el dispositivo no puede cambiarse de simulado a real enviando otro valor.

```mermaid
sequenceDiagram
    participant E as ESP32
    participant B as Broker
    participant R as Receptor
    participant D as MySQL
    E->>B: Publicar lectura
    B->>R: Entregar mensaje
    R->>R: Validar identidad y contrato
    R->>D: Transacción mensaje y mediciones
    D-->>R: Commit o duplicado ya confirmado
    R->>B: Confirmación de aplicación
    B-->>E: Recepción persistida
```

Se propone MQTT QoS 1 y deduplicación en MySQL. Un acuse del broker no equivale a persistencia en la base. El equipo mantiene el mensaje hasta una confirmación de aplicación emitida después del commit; un duplicado idéntico ya almacenado recibe otra confirmación. Una clave repetida con contenido distinto se rechaza y registra como conflicto. No retener telemetría como mensaje retained; el histórico pertenece a MySQL.

Con HTTP, una respuesta exitosa significa persistencia completada o duplicado idéntico confirmado. Si falla MySQL, no confirmar éxito. Los errores permanentes de contrato reciben rechazo explícito para evitar reintentos infinitos; los transitorios admiten reintento con espera creciente. Se registra motivo y referencia sin conservar secretos. Los mensajes no parseables no se fuerzan dentro de una columna JSON: generan un registro técnico limitado y saneado.

La capacidad de cola, persistencia local y comportamiento ante reinicio del ESP32 se fijan al seleccionar hardware. No se promete cero pérdidas ante colas llenas, fallo eléctrico o almacenamiento defectuoso; esas brechas deben quedar identificadas. El servidor no sustituye una hora inválida por una hora de captura inventada: conserva recepción y calidad, y aplica la política del contrato.

Cadencia inicial de ensayo: 10 segundos. Umbral inicial de desconexión: 60 segundos sin comunicación aceptada, configurable por dispositivo. Un testamento MQTT puede ayudar a detectar cortes, pero la última recepción en servidor sigue siendo referencia operativa.

## 8. Procesamiento, modelos y alertas

Un proceso dedicado ejecuta ciclos de análisis, inicialmente cada cinco segundos para reglas operativas y detección de desconexión. Agregaciones se recalculan por intervalos afectados, con claves únicas por punto/origen/granularidad/inicio. Un cursor durable y una ventana de reprocesamiento permiten reiniciar sin perder trabajo; lecturas tardías fuera de la ventana se marcan para recálculo explícito.

La ingesta no entrena modelos ni genera informes extensos. Separar el proceso de API del analítico evita multiplicar modelos en memoria al aumentar procesos de atención; cada proceso tiene su propia memoria, como explica [FastAPI sobre despliegue](https://fastapi.tiangolo.com/deployment/concepts/).

Las tareas deben ser idempotentes. Inicialmente existe una sola instancia analítica; no arrancar el programador dentro de cada proceso HTTP. Alertas se deduplican por episodio y se persisten junto con su evidencia. La creación de alerta y notificación interna usa una misma transacción. Las extensiones de entrega externa usarán el registro pendiente en MySQL como cola durable de salida, con intentos y recuperación de trabajos interrumpidos.

Datos crudos → validación/calibración → consumo por frontera hidráulica → agregaciones → features → comparación temporal → modelo o baseline → predicciones. Cada paso conserva origen y versión. Se prohíbe sumar entrada y salida del mismo reservorio como si fueran consumos independientes.

Entrenamiento inicial ejecutado explícitamente por el equipo técnico, con artefacto privado, manifiesto, hash de dataset, variables, particiones y MAE. Los modelos del piloto se evalúan por instalación/origen; modelos globales entre organizaciones requieren una decisión posterior sobre uso de datos. No cargar artefactos de modelos aportados por usuarios. Se genera pronóstico de 24 horas solo cuando se cumplen controles documentados de historial y cobertura; mínimo definitivo pendiente de datos. Los resultados simulados nunca certifican precisión real.

## 9. API y experiencia de los clientes

Prefijo propuesto `/api/v1`. Familias: `auth`, `perfil`, `organizaciones`, `membresias`, `invitaciones`, `activaciones`, `instalaciones`, `dispositivos`, `mediciones`, `consumos`, `predicciones`, `alertas` y `reportes`. El hito 6 definirá rutas, payloads, códigos y ejemplos exactos; esto no es todavía un contrato OpenAPI.

Todas las listas tendrán paginación y límites de intervalo/tamaño. Los errores incluyen un código estable y un identificador de seguimiento, sin trazas internas. CSV mantiene filtros, permisos, unidades y origen; se neutralizan fórmulas en campos de texto.

La web concentra administración y exportaciones. Android incluye registro, sesión, incorporación, invitaciones, dashboard, históricos y atención autorizada de alertas. Las consultas periódicas se suspenden en segundo plano y se reanudan al regresar. Sin red se muestra último dato con su fecha y estado desactualizado; no se encolan acciones de control offline. Push pertenece a P1 y no se sustituye por una promesa de consultas en segundo plano.

## 10. Despliegue propuesto

```mermaid
flowchart LR
    CLIENTES[Web y Android] -->|443 HTTPS| P[Proxy y archivos web]
    CASA[ESP32 casa] -->|8883 MQTT TLS| M[Mosquitto]
    UNI[ESP32 universidad] -->|8883 MQTT TLS| M
    subgraph HOST[Servidor piloto único]
        P --> A[API]
        M --> R[Receptor MQTT]
        A --> D[(MySQL privado)]
        R --> D
        J[Proceso analítico] --> D
        J --> V[Volumen de artefactos]
    end
```

Separar bases, credenciales y volúmenes de desarrollo y piloto. En Compose, MySQL no publica su puerto a Internet; API accesible detrás del proxy y broker con políticas propias. Solo exponer los servicios necesarios. Migraciones se ejecutan una sola vez antes de iniciar la nueva versión, con cuenta separada de la cuenta operativa.

El servidor único es una propuesta acorde al piloto, sin alta disponibilidad. Proveedor, dominio, recursos y presupuesto están pendientes; no se contrata ni despliega nada en este hito. Desarrollo puede comenzar localmente. Android físico debe usar una dirección alcanzable del servidor de desarrollo, no el localhost del teléfono. No publicar un equipo personal ni abrir redes universitarias sin acordar el despliegue.

Las copias diarias deben guardarse fuera del volumen y, para cubrir fallo del servidor, fuera del host. Respaldar MySQL, manifiestos y artefactos; proteger acceso y probar restauración. Objetivos RNF-13: pérdida máxima de 24 horas y recuperación en cuatro horas, todavía no verificados.

## 11. Observabilidad y fallos

| Situación | Comportamiento previsto |
| --- | --- |
| MySQL no disponible | API declara indisponibilidad; ingesta no confirma persistencia y equipos reintentan dentro de capacidad. |
| Broker o receptor caído | Web consulta el histórico disponible; estado del equipo envejece y se detecta desconexión. |
| Proceso analítico detenido | Persisten lecturas; predicciones y agregados muestran última actualización; reanudación desde cursor. |
| Sensor inválido o sin calibración | Calidad y motivo visibles; no se transforma automáticamente en cero ni alimenta control. |
| Cambio de permiso | Nueva petición utiliza membresía vigente y rechaza acciones ya no autorizadas. |
| Modelo no disponible | Mostrar ausencia de previsión o baseline válido identificado, nunca una cifra inventada. |

Registrar identificador de petición/mensaje, latencias, errores y estado de procesos sin secretos. Separar liveness de readiness: un proceso vivo no implica base disponible. Medir retraso de ingesta, del análisis y de visualización. Restringir endpoints internos de diagnóstico.

## 12. Extensiones P1

Costos: servicio de tarifas transforma volumen en importe y preserva versión, fuente y desglose. Recomendaciones: reglas explicables sobre evidencia. Push: adaptador externo y cola durable, proveedor pendiente. Control: servicio de órdenes persistidas con UUID, expiración, autorización e interbloqueos; publicación tras commit, reintentos idempotentes y confirmación del controlador.

En control no usar comandos retained. El ESP32 comprueba caducidad, duplicados y límites locales aun sin servidor. Pérdida de confirmación significa estado desconocido. El estado seguro depende del proceso físico y se definirá con el banco de pruebas; ML no decide directamente la energización.

## 13. Estructura prevista del repositorio

```text
backend/
  app/
    api/                 # Rutas y contratos
    core/                # Configuración, identidad, permisos
    modules/             # Servicios por dominio
    repositories/        # Acceso a MySQL
    iot/                 # Adaptadores HTTP/MQTT
    analytics/           # Agregaciones, reglas, features y modelos
    jobs/                # Ejecución y recuperación de tareas
  tests/
frontend/                # Web React
mobile/                  # Android React Native
esp32/                   # Firmware y documentación de calibración
broker/                  # Configuración sin secretos
database/                # Base 001 y migraciones
scripts/                 # Simulación, provisionamiento y operación
docs/                    # Hitos, contratos y manuales
infra/                   # Despliegue y proxy
```

Es una estructura futura; este hito solo genera documentación. Los nombres físicos del esquema permanecen en español y las interfaces IoT conservan campos técnicos ya definidos. Las dependencias se añaden al implementar su función, con justificación y versión fijada.

## 14. Decisiones que habilitan el hito 4

Diseñar sin duplicar entidades: sesiones revocables; verificación/recuperación; invitaciones; provisionamiento previo y activación; historial de atención de alertas; estado durable de tareas/reintentos. Reutilizar auditoría y notificaciones cuando satisfagan los requisitos en vez de crear tablas equivalentes.

El SQL 001 se conserva como base versionada. La revisión entidad-relación determinará qué migraciones son necesarias y cómo tratar registros existentes; este documento no modifica el esquema.

Pendientes materiales: confirmar activación y acceso por invitación; aceptar React Native o indicar experiencia del equipo; teléfono Android objetivo; servidor y correo; hardware y acceso universitario; retención de datos. Los valores operativos propuestos se ajustarán con pruebas, no con promesas de rendimiento.

## 15. Verificación del diseño y cierre

Antes de aceptar implementación: probar revocación efectiva, aislamiento de dos organizaciones, doble reclamación concurrente, reconexión con duplicados, reinicio del análisis, generación de alertas y comparación de modelos con cortes temporales. Medir los objetivos de latencia con dos equipos y cuatro usuarios, comprobar APK físico y restaurar copias.

Resultado del hito: arquitectura documentada con componentes, flujos, despliegue, decisiones y límites. Estado técnico: planificado. Siguiente hito: validar modelo entidad-relación y diccionario de datos contra esta arquitectura y los requisitos, antes de crear migraciones y backend.
