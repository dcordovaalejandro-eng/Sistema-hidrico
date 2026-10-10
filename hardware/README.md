# Prototipo físico HidroSense v0.1

Estado: **diseño de ingeniería; hardware aún no comprado ni ensamblado**  
Fecha: **2026-10-06**

## Objetivo de esta versión

Construir un HidroSense de piloto capaz de medir un reservorio real y enviar al
backend existente:

- caudal instantáneo y volumen acumulado;
- nivel del agua;
- presión;
- pH;
- turbidez en NTU;
- estado del equipo y calidad de cada lectura.

Esta versión corresponde primero a **HidroSense Basic**. Deja interfaces
eléctricas y lógicas preparadas para HidroSense All Control, pero no energiza una
electroválvula o bomba hasta superar las pruebas de sensores, comunicaciones y
seguridad.

## Arquitectura seleccionada

```text
                       ┌───────────────────────────┐
Caudal (pulsos) ──────>│ entrada aislada           │
Nivel A02YYUW ────────>│ UART                      │
Presión 0.5–4.5 V ────>│ divisor ─┐                │
pH analógico ─────────>│ divisor ─┼─> ADS1115/I²C │ ESP32-S3 ── Wi-Fi ── MQTT/TLS
Reserva analógica ────>│ divisor ─┘                │      │
Turbidez RS-485 ──────>│ transceptor aislado/UART  │      ├─ HTTPS de recuperación
RTC DS3231 ───────────>│ I²C                       │      └─ microSD/cola offline
                       └───────────────────────────┘
```

El mensaje conserva el contrato
[`contracts/iot-v1.schema.json`](../contracts/iot-v1.schema.json). La telemetría
real siempre usa `origen=real`; una bancada simulada usa otra identidad y
`origen=simulado`.

## Decisiones técnicas

### Controlador

ESP32-S3-DevKitC-1 con un módulo de al menos 8 MB de flash y PSRAM. El ESP32-S3
incorpora Wi-Fi, periféricos suficientes y funciones de seguridad. Para producto
se migrará de la placa de desarrollo a una PCB propia con módulo certificado.

### Adquisición analógica

Se usa ADS1115 de 16 bits alimentado a 3.3 V. Las salidas de 5 V se reducen y
protegen antes del ADC. No se conectará ninguna señal de 4.5/5 V directamente al
ESP32 o al ADS1115 alimentado a 3.3 V.

### Turbidez

La versión de campo usa un sensor industrial RS-485/Modbus que entrega NTU. El
sensor económico SEN0189 sólo entrega turbidez relativa y no puede generar una
lectura `turbidez_ntu` válida sin una caracterización metrológica independiente.

### Persistencia

La implementacion inicial conserva una cola FIFO en microSD, con tope de siete
dias (60.480 muestras) o 256 MiB y liberacion tras ACK correlacionado. El objetivo
de diseno es 30 dias a una muestra cada 10 segundos; requiere validar capacidad,
desgaste y recuperacion en el modulo fisico antes de declarar esa autonomia.

### Transporte

- MQTT 3.1.1/5 sobre TLS, QoS 1, para operación normal.
- HTTPS para aprovisionamiento y recuperación por lotes.
- Credencial distinta por dispositivo.
- Certificado de CA verificado; nunca TLS sin validación.

## Documentos de construcción

- [Lista de materiales](BOM_PROTOTIPO.md)
- [Cableado y alimentación](CABLEADO_PROTOTIPO.md)
- [Montaje y validación](PRUEBAS_PROTOTIPO.md)
- [Ficha que debe levantarse en la instalación](FICHA_INSTALACION.md)

## Etapas físicas

1. **Bancada seca:** alimentación, ESP32, RTC, microSD y comunicaciones.
2. **Bancada húmeda:** recipiente pequeño y sensores, sin actuadores.
3. **Circuito hidráulico:** flujo y presión con recirculación controlada.
4. **Instalación real en observación:** lectura paralela, sin controlar agua.
5. **All Control:** electroválvula en banco con parada física.
6. **Campo controlado:** automatización después de análisis de riesgos y pruebas.

## Reglas de seguridad

- La electrónica de baja tensión estará en gabinete IP65 o superior, fuera de la
  zona de salpicadura y condensación.
- Sensores sumergibles y pasamuros usarán prensaestopas adecuados.
- No se modifica una tubería presurizada sin cerrar, drenar y verificar presión.
- Ningún prototipo no certificado se instalará como parte permanente de una línea
  de agua potable.
- Una bomba de red eléctrica requiere protecciones, contactor y electricista
  calificado; nunca se conecta directamente a un relé de placa de pruebas.
- Los datos simulados no comparten tópicos ni permisos de actuadores reales.

## Información que falta para cerrar la compra

La BOM es deliberadamente provisional hasta completar
[`FICHA_INSTALACION.md`](FICHA_INSTALACION.md). Diámetro y material de tubería,
altura del reservorio, presión máxima, distancia al Wi-Fi y disponibilidad de
energía determinan conectores, rangos y gabinete definitivos.



## Proyecto de firmware (10 de octubre de 2026)

Existe un proyecto PlatformIO compilable para ESP32-S3 en [firmware](firmware/README.md). Incluye MQTT/TLS, identidad/origen real, payload del contrato y cola durable FIFO en microSD con ACK de aplicacion correlacionado. Los cinco canales siguen como sin_dato hasta integrar drivers y calibracion. No implementa OTA ni actuadores; la cola no esta aceptada en hardware y no conectar a una instalacion real antes de ensayarla.
