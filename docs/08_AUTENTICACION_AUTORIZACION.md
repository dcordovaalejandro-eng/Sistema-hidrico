# Hito 8 — Autenticación y autorización

Estado: núcleo implementado y probado en MySQL 8.0.43 aislado. No equivale a despliegue productivo ni validación en MySQL 8.4.

## Implementado

| Función | Comportamiento |
| --- | --- |
| Registro | Correo normalizado y validado, nombre y contraseña de 12–128 caracteres; cuenta inicialmente sin correo verificado. No concede organización ni rol global. |
| Contraseñas | Argon2id, verificación con coste equivalente para cuentas desconocidas y rehash si cambia configuración. |
| Login Android | JWT de acceso y renovación aleatoria en JSON; el futuro cliente deberá guardar esta última en almacenamiento seguro. |
| Login web | JWT en JSON; refresh HttpOnly/Secure/SameSite=Strict y CSRF vinculado a sesión; Origin permitido obligatorio. |
| JWT | HS256 fijado en servidor; firma, issuer, audience, exp, iat, nbf, sub y sid comprobados. |
| Sesión vigente | Cada petición protegida consulta usuario/sesión activos y vencimiento en MySQL. |
| Renovación | Hash SHA-256 del token aleatorio en base; rotación y consumo transaccionales bajo bloqueo. |
| Reutilización | Revoca la familia de sesión y confirma la revocación antes de devolver 401. Los clientes deben serializar refresh. |
| Logout | Revoca sesión y borra ambas cookies respetando sus paths. |
| Perfil | Solo cuenta propia; edición de nombre y cambio de contraseña verificando la actual. |
| Cambio de contraseña | Invalida todas las sesiones del usuario en la misma transacción del cambio. |
| Organizaciones | Solo lista organizaciones activas con membresía vigente; paginación con cursor firmado y ligado al usuario/filtro. |
| Miembros | Consulta reservada a administrador de la organización; rol se comprueba en MySQL, no en un JWT antiguo. |
| Instalación | Debe pertenecer a la organización autorizada, incluso si el cliente manipula el path. |
| Auditoría | Registra alta, login/logout, reutilización y cambios sensibles sin secretos. |

Los módulos se encuentran en `backend/app/api/auth.py`, `core/security.py`, `repositories/auth.py`, `services/auth.py` y `services/access.py`. Todos los SQL reciben parámetros, no interpolan datos del usuario.

## Límites de intentos

Contadores atómicos persistidos en `limites_intentos`, con claves HMAC de operación/sujeto; ventana por defecto 15 minutos. Implementación conservadora: cuenta todos los intentos, incluidos exitosos, no solo fallos. Límite de login por correo y cambio de contraseña por usuario: cinco; login/password por IP: 50; registro por IP: 20; refresh por IP: 100. Los límites por sujeto se configuran con AUTH_ATTEMPTS; la ventana con AUTH_WINDOW_SECONDS. 429 incluye Retry-After conservador.

Un valor vencido se reinicia cuando vuelve a usarse. Programar limpieza de filas expiradas en operación para evitar crecimiento indefinido; esa tarea aún no existe. El secreto HMAC se deriva de JWT_SECRET con separación por propósito. Su rotación debe planificarse junto a sesiones, CSRF y cursores.

## Corrección del contrato web

La cookie CSRF debe poder leerse desde la página principal del mismo origen: se corrigió Path a `/`. La cookie refresh permanece restringida a `/api/v1/auth/web` y HttpOnly. Ambas son Secure y SameSite=Strict. El servidor verifica Origin y la firma de CSRF ligada a la sesión; el token CSRF no es una credencial de login. OpenAPI y documento del hito 6 se actualizaron para reflejarlo.

## Pruebas y evidencia

- 36 pruebas aprobadas: 20 unitarias/contratos, una integración de conexión y 15 casos de autenticación/autorización sobre MySQL.
- Incluyen Argon2id, duplicado de correo, validación, perfil, JWT alterado/vencido/issuer-audience incorrectos, usuario desactivado, sesión vencida en base, logout y contraseña con revocación.
- Se probaron cookies/CSRF/Origin, separación de clientes, límites persistidos, cuatro roles, organización desactivada, cambio inmediato de membresía/rol y cursores manipulados o de otro usuario.
- Dos refresh simultáneos con el mismo token: resultados 200 y 401; el token del ganador deja de funcionar después de la detección de reutilización. No se mantiene una renovación válida tras el replay.
- Ensayo HTTP real con Uvicorn: registro 201, perfil 200, logout 204 y acceso posterior con el token revocado 401.
- pip check sin incompatibilidades. Persisten dos avisos de deprecación de bibliotecas de pruebas, sin fallos.

Instancia temporal en 127.0.0.1:33317 y base `hidrico_h8_auth`, creada para este hito. No se utilizó el servicio MySQL80 del usuario. Las cuentas de prueba no representan usuarios reales. Servidores temporales apagados al terminar; datos de ensayo conservados fuera de las bases del usuario.

## Pendientes y siguiente paso

No se implementaron todavía verificación/recuperación por correo, invitaciones, alta administrativa de organizaciones/instalaciones, vinculación por serial ni cambios de membresía desde API. Las pruebas configuran membresías mediante fixture SQL; no se ofrecen endpoints que eludan aprobación o permisos. RF-05 y recuperación requieren el canal de correo y sus decisiones pendientes. El usuario nuevo puede registrarse e iniciar sesión, pero verá organizaciones vacías hasta implementar incorporación en hito 9.

No se modificaron esquema 004 ni migraciones. Antes de despliegue: probar MySQL 8.4, configurar usuario SQL de privilegio mínimo, secreto aleatorio, proxy/TLS y política de retención. La autenticación no expone servicios de administración global ni provisionamiento técnico.

Siguiente hito: 9, gestión administrativa e incorporación, utilizando la autorización por organización ya disponible. Instrucciones de ejecución en [backend/README.md](../backend/README.md).
