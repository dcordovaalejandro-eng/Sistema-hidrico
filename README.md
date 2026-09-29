# Sistema Hídrico

## Despliegue objetivo

La aplicación está preparada para ejecutar FastAPI y la web en Railway, usar
PostgreSQL administrado por Supabase y conservar Cloudflare como DNS/proxy. El
login propio (JWT, sesiones y cookies seguras) se mantiene. Consulta la
[guía de despliegue](docs/DESPLIEGUE_RAILWAY_SUPABASE.md) y el
[esquema Supabase](database/supabase/README.md).

Las referencias posteriores a MySQL describen la implementación y validaciones
históricas anteriores a esta migración; no son la configuración de despliegue
actual.

La interfaz web utiliza la identidad **Yaku Insight — Water Intelligence System**. Paleta, tipografía, símbolo derivado de las imágenes aportadas y guía de reemplazo por el archivo maestro: [web/README.md](web/README.md).

## Módulo de analítica implementado

Patrones por punto, anomalías observadas con evidencia, pronósticos de 6/12/24 horas, bandas de incertidumbre, evaluación MAE, alertas predictivas e incidentes operativos con notificaciones web están implementados en FastAPI y `web/`. Requiere migración **006** y datos históricos suficientes para pronosticar; no genera predicciones ficticias. El dashboard consulta sólo origen real y señala probabilidades heurísticas no calibradas. Un [ejecutor independiente](backend/README.md#analítica-automática) puede generar incidentes periódicamente cuando se configure como proceso supervisado; no corre automáticamente al iniciar FastAPI.

El alta de cuenta no requiere hardware; la [vinculación opcional del prototipo](docs/VINCULACION_PROTOTIPO.md) usa serial y activación de un solo uso. El modelo físico se obtiene del inventario técnico, no de una elección del cliente.

El motor tarifario del hito 18 calcula estimaciones desde volumen (litros), no predice dinero. La cotización por contrato exige una tarifa versionada vigente y volúmenes declarados; no hay tarifas oficiales cargadas. Ver [supuestos y uso](docs/TARIFAS_IMPLEMENTACION.md).

Ver [estructura, objetivos, ejemplos de API y alertas, configuración y pruebas](docs/ANALITICA_IMPLEMENTACION.md). Ejemplo: `GET /api/v1/analytics/predictions?instalacion_id=1&horizonte=24` con token Bearer. `POST /api/v1/analytics/runs` persiste resultados y alertas. Una alerta en tiempo real describe una condición presente; una predictiva estima riesgo futuro; un patrón describe demanda histórica.

La sección siguiente conserva el estado histórico del hito 9. Para la analítica y la versión actual del esquema, prevalece la documentación enlazada arriba.

## Estado actual del desarrollo

Existe un [backend FastAPI](backend/README.md) con conexión PostgreSQL/Supabase, autenticación y gestión multiusuario, además de un [dashboard web conectado](web/README.md). SMTP real sigue sin configurar ni validar. El [contrato API/IoT](docs/06_CONTRATOS_COMUNICACION.md) y las migraciones hasta 006 están disponibles. El prototipo, MQTT, actuadores y validación del ML con datos reales siguen pendientes. El resto de este README describe arquitectura objetivo y puede contener texto histórico; no debe interpretarse como capacidad ya verificada.

Sistema inteligente para monitoreo, análisis y gestión del consumo del agua en tiempo real, basado en sensores IoT, mensajería MQTT, procesamiento con Python y visualización en un dashboard web.

## Descripción del proyecto

Este proyecto integra dispositivos ESP32 con sensores de flujo, nivel, presión o calidad de agua, enviando datos a través de MQTT con Mosquitto. Los datos son procesados por una API en Python con FastAPI, almacenados en una base de datos MySQL y analizados con Scikit-learn para detectar patrones, anomalías o predicciones relevantes del comportamiento del sistema hídrico.

La información se presenta en una interfaz web con React y JavaScript para un dashboard de monitoreo y análisis operativo.

## Objetivo general

Desarrollar un sistema de gestión hídrica inteligente que permita:

- recolectar datos de consumo y estado de infraestructura en tiempo real,
- centralizar información desde sensores IoT,
- analizar tendencias y comportamientos con machine learning,
- visualizar indicadores clave en un dashboard interactivo,
- apoyar la toma de decisiones para optimización del uso del agua.

## Stack tecnológico

- Microcontrolador: ESP32
- Mensajería: MQTT
- Broker: Mosquitto
- Backend/API: Python + FastAPI
- Base de datos: MySQL
- Machine Learning: Scikit-learn
- Frontend: React + JavaScript
- Integración y control: API REST + WebSocket / consumo de datos en tiempo real
- Herramientas: Git, GitHub, VS Code

## Arquitectura propuesta

```text
ESP32 sensores --> MQTT (Mosquitto) --> FastAPI --> MySQL
                               |
                               +--> Scikit-learn (predicciones/análisis)
                                                       |
                                                       +--> React dashboard
```

## Funcionalidades principales

- Captura de datos desde sensores conectados al ESP32.
- Publicación de lecturas por MQTT.
- Recepción y validación de mensajes desde Mosquitto.
- Almacenamiento de registros históricos en MySQL.
- Procesamiento y limpieza de información.
- Análisis predictivo con modelos basados en Scikit-learn.
- Dashboard web para visualización de métricas y tendencias.
- Monitoreo en tiempo real del sistema hídrico.
- Alertas por valores anómalos o condiciones críticas.

## Estructura sugerida del proyecto

```text
Sistema-Hidrico/
├── README.md
├── backend/                  # FastAPI + lógica de negocio + conexión a MySQL
│   ├── app/
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── ml/
│   └── requirements.txt
├── broker/                   # Configuración de Mosquitto
│   └── mosquitto.conf
├── esp32/                    # Código del ESP32
│   └── firmware/
├── database/                 # Scripts SQL y esquema de MySQL
│   └── schema.sql
├── frontend/                 # React + JavaScript dashboard
│   ├── src/
│   └── package.json
├── docs/                     # Documentación técnica y diagramas
├── .gitignore
└── docker-compose.yml        # Opcional para broker + MySQL + API
```

## Requisitos previos

- Python 3.10 o superior
- pip
- Node.js 18 o superior
- npm
- MySQL Server
- Mosquitto Broker
- VS Code
- Git

## Requisitos de hardware

- ESP32 con sensores de flujo, nivel o presión
- Fuente de alimentación estable
- Conexión Wi-Fi o Ethernet
- Conexión al broker MQTT

## Configuración recomendada

### 1. Instalar Mosquitto

Windows:

- Descargar e instalar Mosquitto desde la página oficial.
- Iniciar el servicio localmente.

Linux:

```bash
sudo apt install mosquitto mosquitto-clients
```

### 2. Instalar backend Python

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Linux/macOS
venv\Scripts\activate      # Windows
pip install fastapi uvicorn mysql-connector-python paho-mqtt scikit-learn pandas
```

### 3. Instalar frontend React

```bash
cd frontend
npm install
```

### 4. Configurar MySQL

Crear la base de datos:

```sql
CREATE DATABASE sistema_hidrico;
USE sistema_hidrico;
```

## Variables de entorno

Crear archivo `.env` en el backend con algo similar a:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=tu_password
DB_NAME=sistema_hidrico
MQTT_BROKER=localhost
MQTT_PORT=1883
```

## Flujo del sistema

1. El ESP32 lee sensores y publica datos por MQTT.
2. Mosquitto recibe los mensajes desde el cliente IoT.
3. FastAPI se conecta al broker y procesa los mensajes.
4. FastAPI guarda los datos en MySQL.
5. Scikit-learn analiza patrones y genera predicciones.
6. React consume la API y muestra métricas e indicadores en tiempo real.

## Casos de uso

- Monitoreo de consumo de agua por hora, día o semana.
- Detección de fugas o consumo anómalo.
- Predicción de demanda futura.
- Seguimiento del estado de infraestructura y sensores.
- Reportes operativos para toma de decisiones.

## Roadmap sugerido

- [ ] Definir el esquema de la base de datos
- [ ] Configurar MQTT + Mosquitto
- [ ] Conectar ESP32 a sensores y publicar datos
- [ ] Crear API con FastAPI
- [ ] Guardar lecturas en MySQL
- [ ] Implementar análisis con Scikit-learn
- [ ] Construir dashboard con React
- [ ] Integrar alertas y reportes
- [ ] Validar pruebas y despliegue

## Consideraciones de seguridad

- Usar variables de entorno para credenciales.
- Limitar acceso a la base de datos y broker.
- Validar entradas del sensor antes de guardar datos.
- Usar autenticación en la API y en el frontend si aplica.
- Asegurar conexiones en entornos de producción.

## Licencia

Este proyecto se distribuye bajo una licencia de uso académico o de desarrollo. Ajustar según el caso de uso final.

## Contacto

Proyecto orientado a la gestión inteligente de recursos hídricos con enfoque en IoT, análisis de datos y visualización operativa.

---

Si quieres, en el siguiente paso puedo dejarte toda la estructura base de carpetas y comenzar con la API FastAPI, el esquema de MySQL y la configuración de MQTT.
