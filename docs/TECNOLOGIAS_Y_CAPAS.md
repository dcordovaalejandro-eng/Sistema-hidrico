# Tecnologías y funcionamiento por capas

Estado del repositorio: 10 de octubre de 2026. Esta guía describe la implementación actual y distingue el código disponible de la integración pendiente en campo. La arquitectura inicial descrita en partes del `README.md` (React web, MySQL y Scikit-learn) es histórica; no representa el despliegue vigente.

## Mapa general

```mermaid
flowchart LR
    ESP[ESP32-S3 + firmware] -->|MQTT sobre TLS, QoS 1| BROKER[Broker MQTT externo]
    BROKER -->|suscripción| BRIDGE[Puente MQTT, proceso separado]
    BRIDGE -->|HTTP con bearer de dispositivo| API[FastAPI /api/v1]
    SIM[Simulador de desarrollo] -->|HTTP| API
    WEB[Web HTML/CSS/JavaScript] -->|HTTPS, cookies| API
    MOBILE[Android React Native / Expo] -->|HTTPS, bearer| API
    API --> SERVICES[Servicios de negocio]
    SERVICES --> REPOS[Repositorios SQLAlchemy]
    REPOS --> DB[(PostgreSQL / Supabase)]
    DB --> WORKER[Proceso periódico de analítica]
    WORKER --> DB
    WORKER -->|resultados y alertas consultables| API
```

El diagrama muestra el flujo previsto para telemetría física. El firmware y el puente MQTT existen en el repositorio, pero la cadena completa con placa, sensores, broker y base de datos no está validada en campo.

## Tecnologías por capa

| Capa | Tecnologías actuales | Función y ubicación |
| --- | --- | --- |
| Dispositivo | ESP32-S3, C++17, Arduino/ESP-IDF, PlatformIO, ArduinoJson, microSD | Captura y cola persistente de mensajes en [`hardware/firmware/`](../hardware/firmware/). El firmware compila; faltan drivers y calibración de los sensores físicos. |
| Transporte IoT | MQTT 3.1.1 con TLS y QoS 1; Paho MQTT en Python | El dispositivo publica en `hidrico/v1/dispositivos/<UID>/telemetria`; el puente [`run_mqtt_ingress.py`](../backend/scripts/run_mqtt_ingress.py) consume el mensaje y devuelve un recibo de aplicación por MQTT. El broker y sus ACL se configuran fuera del repositorio. |
| API | Python 3.12, FastAPI, Uvicorn, Pydantic y pydantic-settings | Rutas HTTP, validación de entradas y configuración en [`backend/app/`](../backend/app/). Entrada principal: [`main.py`](../backend/app/main.py). |
| Negocio | Servicios Python | Autenticación, permisos, organizaciones, dispositivos, ingesta, tarifas y analítica en [`backend/app/services/`](../backend/app/services/). Las rutas delegan aquí las reglas operativas. |
| Persistencia | PostgreSQL en Supabase, SQLAlchemy 2 y Psycopg 3 | Los repositorios en [`backend/app/repositories/`](../backend/app/repositories/) consultan y escriben datos. El esquema para una base nueva está en [`database/supabase/001_schema.sql`](../database/supabase/001_schema.sql). MySQL y sus migraciones se conservan como historial. |
| Analítica | Python y algoritmos propios de baseline horario, reglas y evaluación | [`backend/app/services/analytics/`](../backend/app/services/analytics/) calcula patrones, anomalías y pronósticos de 6/12/24 horas. [`run_analytics.py`](../backend/scripts/run_analytics.py) ejecuta pasadas periódicas como proceso separado. El motor servido no usa Scikit-learn. |
| Web | HTML, CSS y JavaScript sin framework de interfaz | [`web/`](../web/) contiene landing, autenticación, dashboard y configuración. FastAPI sirve estos archivos y la API en el mismo origen. No hay aplicación React web en esta carpeta. |
| Móvil | React Native 0.74, React 18, Expo 51, React Navigation y Expo SecureStore | [`mobile/`](../mobile/) ofrece el cliente Android piloto: sesión, resumen, alertas y vinculación por QR. Consume la misma API que la web. |
| Despliegue | Docker, Railway, Cloudflare y Supabase | El [`Dockerfile`](../Dockerfile) empaqueta backend y web. Railway ejecuta la API y, si se configura, un segundo servicio de analítica; Cloudflare aporta DNS/proxy; Supabase aloja PostgreSQL. Véase la [guía de despliegue](DESPLIEGUE_RAILWAY_SUPABASE.md). |
| Contratos y pruebas | OpenAPI, JSON Schema, pytest, Node.js | [`contracts/`](../contracts/) define la API y mensajes IoT; las pruebas residen en `backend/tests/`, `web/tests/`, `mobile/src/*.test.*` y `database/supabase/tests/`. |

## Cómo funciona cada capa

### 1. Captura e ingreso de datos

El firmware prepara sobres con `uid`, `boot_id`, `secuencia`, origen y lecturas según [`iot-v1.schema.json`](../contracts/iot-v1.schema.json). Guarda cada sobre en una cola microSD antes de enviarlo. Un recibo MQTT del broker por sí solo no libera la cola: espera la confirmación correlacionada de la aplicación (`persistido` o `duplicado`). La integración física de sensores y las pruebas de durabilidad de la microSD siguen pendientes.

El puente MQTT valida que el UID y el tipo del mensaje coincidan con el tópico y lo reenvía a `POST /api/v1/iot/mensajes` con la credencial individual del dispositivo. La API valida identidad, contrato, magnitudes y duplicados antes de persistir. También se puede usar la entrada HTTP directamente; el simulador de desarrollo la usa con datos etiquetados `simulado`. Los datos simulados se mantienen separados de los reales.

### 2. API y reglas de negocio

[`backend/app/api/`](../backend/app/api/) agrupa las rutas de autenticación, administración, IoT, analítica, tarifas y salud. Los modelos Pydantic validan el cuerpo de las solicitudes. Los servicios comprueban permisos y aplican reglas; los repositorios encapsulan el acceso SQL. La web utiliza sesión y cookies seguras; Android usa tokens y almacena la renovación mediante Expo SecureStore. Ningún cliente necesita credenciales de PostgreSQL.

### 3. Base de datos y analítica

PostgreSQL guarda cuentas, sesiones, organizaciones, instalaciones, inventario, mensajes y mediciones, además de resultados y alertas analíticas. La conexión del backend usa SQLAlchemy/Psycopg y fija UTC. El proceso analítico consulta datos autorizados de instalaciones activas y de origen real, calcula resultados con historia suficiente y los persiste para que la API los entregue a los clientes. El proceso periódico se inicia por separado; arrancar FastAPI no lo pone a correr automáticamente.

Los pronósticos y bandas son estimaciones operativas. La validación con telemetría física calibrada y eventos reales sigue pendiente; las bandas no se presentan como probabilidades calibradas de fuga.

### 4. Presentación y operación

FastAPI sirve la web estática y `/api/v1` bajo el mismo dominio. El dashboard consulta organizaciones e instalaciones autorizadas, resumen, analítica y alertas; permite filtrar el origen `real` o `simulado`. La app Android consulta esos recursos por HTTPS y añade caché local de solo lectura para pérdida de red. Ninguna pantalla debe convertir una ausencia de datos en mediciones ficticias.

La imagen Docker incluye la API y la web. El despliegue descrito usa Railway para el servicio HTTP, un servicio independiente para el trabajador analítico, Supabase para la base y Cloudflare para DNS/proxy. El puente MQTT requiere además un broker, credenciales y ejecución supervisada propios; no lo inicia el `Dockerfile` por defecto.

## Límites actuales

- La compilación del firmware y las pruebas locales del puente no acreditan operación de extremo a extremo con placa, sensores, broker TLS y microSD reales.
- La aplicación móvil tiene código y pruebas locales, pero la aceptación en un dispositivo Android conectado a una API de ensayo sigue pendiente.
- El esquema PostgreSQL y el despliegue requieren configuración externa. Las referencias a MySQL, React web y Scikit-learn en documentos de diseño antiguos no deben usarse para instalar esta versión.

Para detalles operativos: [backend](../backend/README.md), [web](../web/README.md), [móvil](../mobile/README.md), [firmware](../hardware/firmware/README.md), [ingreso MQTT](INGRESO_MQTT.md) y [despliegue](DESPLIEGUE_RAILWAY_SUPABASE.md).
