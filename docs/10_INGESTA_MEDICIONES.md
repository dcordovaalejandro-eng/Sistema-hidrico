# Hito 10 — Ingesta HTTP de mediciones

## Estado

Implementación inicial disponible en `POST /api/v1/iot/mensajes`. El flujo es transaccional: autentica el dispositivo, valida el sobre y las lecturas, persiste el mensaje original y las mediciones, actualiza la última comunicación y confirma únicamente después del commit.

MQTT, almacenamiento seguro de credenciales de dispositivo y pruebas contra MySQL 8.4 permanecen fuera de esta entrega.

## Comportamiento

- `201` para un mensaje nuevo persistido.
- `200` para el mismo `uid + boot_id + secuencia` con contenido idéntico.
- `409 CLAVE_IOT_CONFLICTIVA` si la misma clave llega con contenido diferente.
- `401 DISPOSITIVO_NO_AUTORIZADO` para dispositivo inexistente, revocado o credencial inválida.
- `422` para sensores, magnitudes, calibraciones, rangos o relaciones inválidas.
- El origen del mensaje debe coincidir con el origen inmutable del dispositivo.
- `telemetria` requiere lecturas; `estado` no admite lecturas.
- Las lecturas válidas/sospechosas requieren calibración vigente y respetan su rango configurado.
- Los mensajes con reloj no válido conservan `recibido_en` y dejan `capturado_en` en NULL.

La autorización usa HTTP Bearer individual. En el entorno actual `credencial_ref` representa el secreto que debe resolver el adaptador de provisionamiento; no se devuelve ni se registra. Antes de un piloto debe sustituirse por un almacén de secretos o hash dedicado.

## Verificación

La suite existente continúa aprobada (`47 passed`, con pruebas MySQL aisladas omitidas cuando no se habilita una instancia). La prueba de integración específica de ingesta debe ejecutarse con una base MySQL aislada habilitada y cubrir mensaje nuevo, duplicado idéntico, conflicto, sensor desconocido, rango calibrado y rollback.
