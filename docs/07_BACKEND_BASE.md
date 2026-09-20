# Hito 7 — Backend base

Estado: infraestructura inicial implementada y probada; funcionalidades de negocio pendientes de los hitos siguientes.

## Implementación

- FastAPI en [app/main.py](../backend/app/main.py), con fábrica de aplicación y ciclo de vida de conexiones.
- Configuración desde variables de entorno y `.env`, validada y sin secretos en Git.
- Repositorio SQLAlchemy/PyMySQL con conexión UTC y control de disponibilidad.
- Servicio de readiness que comprueba versiones 001–004.
- Errores uniformes, request_id, CORS explícito y protección del diagnóstico.
- `/health/live`, `/health/ready` y documentación OpenAPI de la implementación actual.
- Entorno virtual local y dependencias fijadas.

## Evidencia

21 pruebas aprobadas, incluida lectura real de MySQL temporal 8.0.43. También se inició Uvicorn en 127.0.0.1:8001: liveness y readiness respondieron 200. Se comprobaron rechazo de diagnóstico sin credencial, esquema incompleto, errores sin secretos, validación, CORS, rutas aún no implementadas y configuración inválida.

El contrato OpenAPI del hito 6 se validó con openapi-spec-validator; esquemas y ejemplos IoT con jsonschema Draft202012Validator y FormatChecker. Esto completa la validación estructural que antes estaba pendiente; no prueba reglas de negocio ni peticiones de las 53 operaciones futuras.

pip check no detectó incompatibilidades de dependencias. Dos advertencias de deprecación en bibliotecas de pruebas quedaron registradas, sin pruebas fallidas. No se ejecutaron pruebas en MySQL 8.4. Los servidores temporales se apagaron después del ensayo; no se alteró el servicio MySQL80 del usuario.

## Ejecución y límites

Ver [instrucciones del backend](../backend/README.md). El usuario debe configurar su conexión local; no se guardaron credenciales ni se dejó un servidor abierto.

No se implementaron registro, login, sesiones, permisos, gestión, ingesta ni modelos ML en esta entrega. Las 53 operaciones del contrato siguen siendo especificación. Las pruebas de permisos reales y datos multiorganización se incorporarán al construir dichos servicios.

Siguiente hito: 8, autenticación y autorización. Usará las tablas de sesiones, renovaciones y membresías de 004 y añadirá pruebas de revocación e aislamiento por organización.
