# Contratos v0.1.0

Estado: especificaciones para implementar; no hay servidor funcionando todavía.

- `openapi.json`: 53 operaciones y 59 esquemas para API REST.
- `iot-v1.schema.json`: telemetría y estado, comunes a HTTP/MQTT.
- `iot-recepcion.schema.json`: confirmación de persistencia o rechazo correlacionable.
- `examples/`: ejemplos simulados y un ejemplo inválido intencional.
- [Reglas completas](../docs/06_CONTRATOS_COMUNICACION.md): permisos, transacciones, unidades, límites, errores y reintentos.

Ejecutar desde la raíz:

```powershell
node contracts/verify-contracts.cjs
```

Resultado obtenido: 1442 comprobaciones estructurales correctas. Incluyen referencias, parámetros, unicidad de operaciones, paridad de esquemas y casos de ejemplo. El verificador usa solo un subconjunto de JSON Schema; no es certificación OpenAPI ni sustituye validación completa, pruebas HTTP o reglas del backend.

En el hito 7 también se validaron OpenAPI y ejemplos IoT con openapi-spec-validator y jsonschema; las pruebas están en `backend/tests/test_contracts.py`. Esto no verifica reglas semánticas ni que existan los endpoints.

El contrato se puede importar en herramientas compatibles con OpenAPI 3.1. La dirección localhost es ilustrativa de desarrollo. No ingresar credenciales reales en visores públicos ni publicar ejemplos que contengan secretos.

El esquema de base es 004. Cambios incompatibles de mensajes requieren nueva schema_version; campos nuevos en respuestas deben coordinarse con validadores estrictos antes de desplegar. Nunca cambiar significado/unidades bajo el mismo nombre.

## Contrato generado actual (2026-10-10)

`contracts/openapi.json` y `analytics.openapi.json` se regeneran con `backend/scripts/update_openapi_contracts.py` directamente desde FastAPI y modelos Pydantic; se desconecta de la base. Hoy documenta 66 operaciones y 44 esquemas. El esquema IoT del OpenAPI se sincroniza con `iot-v1.schema.json` para mantener reglas de calidad, UTC y campos condicionales. `node contracts/verify-contracts.cjs` pasa 1.151 verificaciones; esto verifica estructura, no ejecucion de todas las rutas.
