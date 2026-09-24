# Hito 9 — Gestión administrativa del MVP

## Estado y alcance

API implementada y validada mediante 44 pruebas conjuntas en Python 3.12.2 y MySQL 8.0.43 aislado, puerto 33317. No se ha validado aún MySQL 8.4 ni SMTP externo. No se modificó el servicio MySQL del usuario. Se reutilizan las migraciones 001–004; no hay una nueva migración.

La web y Android compartirán esta API, pero sus pantallas no forman parte de esta entrega. Los actuadores P1 quedan pendientes del alcance ampliado y del control seguro del hito 20: no se declara completada esa actividad del listado general.

## Funcionalidades disponibles

- Crear organizaciones con una membresía de administrador para su creador.
- Consultar miembros y modificar rol/estado sin eliminar al último administrador activo.
- Crear, listar y editar instalaciones, reservorios, puntos y sensores; desactivar reservorios, puntos y sensores sin borrar histórico.
- Provisionar equipos mediante una CLI técnica separada y vincularlos por serial más código secreto de un solo uso, válido siete días.
- Consultar y revocar dispositivos. Un serial no puede pertenecer simultáneamente a dos instalaciones; el mismo usuario puede repetir su vinculación exitosa sin duplicarla.
- Registrar calibraciones versionadas sin intervalos superpuestos y configuraciones operativas versionadas. Esto guarda reglas; todavía no las ejecuta ni genera alertas.
- Invitar usuarios por correo, listar/revocar invitaciones y aceptarlas con sesión y correo verificado del destinatario. Se comprueba que quien invitó siga siendo administrador activo.
- Verificar correo y recuperar contraseña mediante tokens almacenados como hashes. La recuperación revoca las sesiones previas.

Los miembros activos consultan sus recursos; solo administradores gestionan infraestructura y membresías. Se validan las referencias dentro de la instalación autorizada. Las modificaciones relevantes dejan auditoría sin contraseñas, códigos de activación ni tokens.

Con mediciones existentes se bloquean reasignaciones de sensores/puntos y cambios de geometría que reinterpretarían el histórico; siguen disponibles cambios descriptivos. Los puntos con sensores activos no permiten cambiar función o reservorio. Las desactivaciones de padres requieren desactivar primero sus hijos activos.

## Probar el flujo

1. Seguir [backend/README.md](../backend/README.md), configurar la base migrada y JWT_SECRET e iniciar FastAPI.
2. Abrir `/docs` en desarrollo, registrar una cuenta y usar login Android para obtener un Bearer de prueba.
3. Crear organización, consultar sectores y crear una instalación; conservar los identificadores devueltos.
4. El equipo técnico registra el modelo físico revisado y luego provisiona cada serial mediante las CLI siguientes. El usuario final no obtiene permisos de inventario.
5. Invocar `POST /api/v1/organizaciones/{org}/instalaciones/{inst}/vinculaciones` con `uid` y `codigo_activacion`. El servidor devuelve el modelo registrado después de validar el código; la cuenta puede vincularlo más tarde.
6. Crear reservorios/puntos/sensores según la instalación y registrar calibraciones/configuraciones.

Desde `backend`, con una cuenta de base de datos técnica autorizada configurada en el entorno:

```powershell
.\.venv\Scripts\python.exe scripts\register_prototype_model.py --manifest .\modelo-revisado.json
.\.venv\Scripts\python.exe -m app.provision --serial SIM-CASA-001 --modelo EJEMPLO-P1-R1 --origen simulado --credencial-ref piloto/sim-casa-001 --firmware sim-v1
```

La CLI muestra el código secreto una vez: entregarlo por canal privado, no pegarlo en Git ni registros compartidos. Solo registra inventario y una referencia; **no crea credenciales en Mosquitto ni instala firmware**. Rechaza seriales previamente provisionados; la reemisión de códigos vencidos requiere un procedimiento técnico futuro, no un borrado improvisado.

## Correo: configuración y límites

Configurar SMTP_HOST, SMTP_PORT (465), SMTP_USER, SMTP_PASSWORD, SMTP_FROM y PUBLIC_WEB_URL en el entorno privado. Se usa SMTP con TLS implícito y validación de certificados. Sin configuración, las solicitudes que necesitan entrega responden 503.

PUBLIC_WEB_URL debe ser HTTPS. Los enlaces usan un fragmento `#token=...`; las futuras interfaces deberán leerlo, enviar el token al endpoint correspondiente y retirarlo del navegador. Esas pantallas todavía no existen.

Los envíos son síncronos y no hay cola durable. Ante un fallo de envío se revoca el token creado; para recuperación/verificación se conserva una respuesta genérica que no revela si el correo existe. Una caída entre confirmar la transacción y enviar puede dejar una solicitud sin entregar: repetir la solicitud emite un nuevo token y revoca el anterior. No se garantiza entrega sin configurar, ensayar y supervisar el transporte real.

## Evidencia y pendientes

`backend/tests/test_admin_mysql.py` añade ocho pruebas de integración: flujo de infraestructura, aislamiento/solo lectura, calibraciones e histórico, competencia por serial, último administrador, invitación/recuperación, revocación/expiración/fallo de correo y OpenAPI de ejecución. Los correos usan un buzón falso en memoria; los equipos y las mediciones de prueba están marcados como simulados.

La suite completa suma 44 pruebas aprobadas. Se conservan los datos de prueba en bases aisladas para inspección; las pruebas no se deben ejecutar contra el piloto ni producción. Dos advertencias de deprecación de las herramientas de prueba siguen pendientes. `/openapi.json` de FastAPI refleja rutas implementadas; `contracts/openapi.json` sigue siendo el contrato objetivo completo.

Las calibraciones se crean, no se sobrescriben. Usar vigencias finitas si se prevén versiones sucesivas: cerrar una calibración abierta todavía requiere un procedimiento controlado futuro. Tampoco se implementan traslado/reutilización de seriales revocados, interfaz de administración global ni control de bombas.

La ingesta HTTP inicial se implementó en el hito 10. El siguiente trabajo es ejecutar su integración con MySQL 8.4 y después integrar MQTT.
