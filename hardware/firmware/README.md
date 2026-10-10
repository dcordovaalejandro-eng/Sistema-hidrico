# Firmware HidroSense: base de puesta en marcha

Proyecto PlatformIO para `esp32-s3-devkitc-1` con Arduino, ArduinoJson y el
cliente MQTT de ESP-IDF. La placa elegida por el build es N8, sin PSRAM; la BOM
tambien menciona N8R8 y debe confirmarse la variante antes de fabricar.

## Build

Desde la raiz:

```powershell
platformio run -d hardware/firmware
```

El binario queda en `.pio/build/esp32-s3-devkitc-1/firmware.bin`; `.pio/` esta
ignorado por Git. Build validado el 2026-10-10 con PlatformIO Core 6.1.18,
Espressif32 7.1.3, Arduino-ESP32 2.0.17 y ArduinoJson 7.4.3. `firmware.bin`
ocupa 333.600 bytes (SHA-256 `33F725E9B8650C719100CF3C0277A6063DD7AFD2BE61FF7A3E7F1239CBFC937E`). No se flasheo una placa fisica.

## Conexion y protocolo

1. Copiar `src/secrets.example.h` como `src/secrets.h` y completar credenciales
   unicas para un broker de ensayo. El archivo real esta ignorado por Git.
2. Configurar UID provisionado, usuario/clave MQTT, host, puerto y certificado
   CA PEM. Con un dato faltante el firmware no inicia la conexion. MQTT usa TLS
   con verificacion de CA y MQTT 3.1.1; no existe modo inseguro.
3. Las rutas siguen el contrato: publica en
   `hidrico/v1/dispositivos/<UID>/telemetria` con QoS 1 y escucha
   `hidrico/v1/dispositivos/<UID>/recepcion` tambien con QoS 1. `origen` queda
   fijado a `real`; el broker debe limitar cada identidad a sus propios topicos.
4. La cola durable FIFO vive en microSD SPI (CS=10, SCK=12, MOSI=11, MISO=13).
   Encola cada muestra cada diez segundos incluso sin Wi-Fi; conserva hasta
   60.480 sobres o 256 MiB (lo que ocurra primero). El mas antiguo se reintenta
   cada 30 segundos hasta un recibo `persistido` o `duplicado` correlacionado
   por UID, `boot_id` y secuencia. Un cursor durable con respaldo avanza solo
   ante ACK y evita reescribir el backlog; compacta con temporal/respaldo al
   consumir >=1 MiB y mas de la mitad del archivo. Cola corrupta/truncada bloquea
   envio y nuevas escrituras (fail-closed); MQTT PUBACK nunca libera la cola.

La telemetria se emite cada diez segundos conforme a
[`iot-v1.schema.json`](../../contracts/iot-v1.schema.json). El reloj y las cinco
lecturas son `sin_dato`; no se inventan valores ni se aceptan entradas de
actuadores.

## Limites pendientes

La cola persistente con cursor durable, ACK correlacionado y compactacion acotada esta implementada; tambien encola mientras falta Wi-Fi y el firmware compila. Esto mejora CAP-09, pero no la acepta: sin placa y microSD
no se han ensayado cortes de energia, corrupcion de tarjeta, capacidad efectiva,
desgaste ni ACK de extremo a extremo. Tampoco hay drivers/calibracion fisica, OTA
firmada/rollback ni politica completa para rechazos permanentes/transitorios. No
conectar a una instalacion real hasta completar pruebas de bancada y broker.

## Correcciones de estado del firmware — 10 de octubre de 2026

Se separó la secuencia de captura de la identidad pendiente: fallar serialización o append no altera el mensaje en vuelo. El callback MQTT sólo encola sobres ACK acotados en FreeRTOS; loop es el único propietario de las Strings pendientes y de la transición de confirmación, y compara cada recibo antes de aplicarlo. El estado de conexión usa atomic. La cola de recibos tiene cuatro elementos; saturarla pierde un recibo y obliga a reintento idempotente, no elimina telemetría.

Antes de avanzar cursor se compara el registro durable con el payload pendiente. Tras guardar el avance, un fallo de mantenimiento devuelve confirmación comprometida y bloquea operación: no conserva una identidad vieja sobre una cabecera nueva. loop verifica spoolReady/spoolBlocked y la cola de ACK antes de iniciar red, y vuelve a comprobar bloqueo tras captura y confirmación. Lecturas de registros y cursor ahora tienen límite de longitud y exigen newline. Se verifica longitud y lectura posterior del cursor temporal; el arranque exige que el offset esté en un límite de registro.

La compilación normal PlatformIO pasó (333.453 bytes flash antes de añadir el entorno compile-check). Se añadió un entorno separado `compile-check` con valores ficticios no secretos para incluir las rutas de red en el enlace; no es imagen de despliegue. La compilación predeterminada sigue siendo esp32-s3-devkitc-1.

Este incremento no acredita recuperación ante cortes ni pruebas de comportamiento: faltan inyección de fallos, metadatos de cursor con checksum/generación, revisar transacciones de compactación y medir bloqueo de captura. La tarjeta, sensores y broker físicos siguen sin validar. Mantener CAP-09 parcial y no confundir compilación con durabilidad. Siguiente acción: extraer un adaptador de almacenamiento para ensayar transiciones reales del código con fallos antes/después de cada persistencia, incluido ACK duplicado y cola llena.

Resultado compile-check: SUCCESS, 899.521 bytes flash y 45.596 bytes RAM. Sólo compilación/enlace con configuración ficticia; no se ejecutó ni flasheó. El tamaño superior al build sin provisión confirma que el enlace incluye más rutas de operación, sin demostrar su funcionamiento.

