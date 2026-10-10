# Puente de telemetria MQTT a la API IoT

El proceso `backend/scripts/run_mqtt_ingress.py` suscribe QoS 1 a
`hidrico/v1/dispositivos/+/telemetria` y `.../estado`, valida que UID y tipo del
mensaje coincidan con el topico, y reenvia el sobre a `POST /api/v1/iot/mensajes`
con el bearer individual del dispositivo. La API existente conserva validacion,
identidad, calibracion, deduplicacion y transaccion de persistencia.

Solo despues de un 200/201 correlacionado, el puente publica la respuesta en
`hidrico/v1/dispositivos/<UID>/recepcion` con QoS 1. Paho tiene ACK manual: el
mensaje entrante se confirma al broker despues del PUBACK del recibo de salida.
Un error transitorio no confirma el mensaje y permite redelivery; si la API ya
confirmo el commit, su idempotencia devuelve `duplicado` en la repeticion. Los
rechazos HTTP 4xx publican el esquema de rechazo sanitizado. Un mensaje invalido
sin identificadores correlacionables se descarta sin inventar un recibo.

## Configuracion y ejecucion aislada

Instalar las dependencias fijadas del backend y proporcionar por entorno:

```text
MQTT_INGRESS_HOST=broker.staging.example
MQTT_INGRESS_PORT=8883
MQTT_INGRESS_USERNAME=yaku-ingress
MQTT_INGRESS_PASSWORD=<secreto-del-servicio>
MQTT_INGRESS_CA_FILE=/run/secrets/broker-ca.pem
IOT_INGRESS_API_URL=https://api.staging.example
IOT_DEVICE_CREDENTIALS_FILE=/run/secrets/iot-device-credentials.json
```

El archivo JSON externo tiene forma `{"UID-PROVISIONADO":"bearer-del-dispositivo"}`.
Debe mantenerse fuera del repositorio y con permisos restringidos. Cada bearer
debe coincidir con la credencial que espera el registro de ese equipo en la API;
no usar el usuario/clave de servicio del broker como bearer de dispositivo. La
resolucion integrada con un vault queda pendiente.

Ejecutar desde `backend` con el entorno aislado:

```powershell
.\.venv\Scripts\python.exe scripts/run_mqtt_ingress.py
```

En staging/produccion solo se acepta HTTPS para la API. HTTP se permite en
loopback durante desarrollo. TLS del broker valida CA y nombre del host; no hay
opcion insegura. La cuenta MQTT del puente requiere ACL de lectura limitada a
telemetria/estado y escritura limitada a recibos; los equipos solo publican y
leen los topicos de su propio UID. Supervisar una sola instancia del puente y
proteger el archivo de credenciales como secreto operativo.

## Evidencia y limites

`backend/tests/test_iot_mqtt.py` (10 pruebas) comprueba routing, paridad UID/tipo, uso del
bearer, respuestas persistidas/duplicadas, rechazo sanitizado y errores
transitorios. Paho MQTT 2.1.0 y su API de ACK manual estan instalados/verificados.
No hay broker aislado configurado en este entorno: aun falta probar TLS, ACL,
QoS 1 de extremo a extremo, caida/reconexion y commit seguido de perdida de ACK.
El mapeo de secretos es archivo operativo externo, no una integracion con vault.
