# Hito 13 — Dashboard web conectado

La portada y el login están en `web/index.html`. Después del acceso, `/dashboard`
restaura la sesión segura y consulta exclusivamente datos reales. La gestión de
cuenta, organizaciones, instalaciones e inventario vive dentro de
`/dashboard/configuraciones`. `web/demo.html` conserva la demostración pública
como una experiencia separada y explícitamente simulada. El antiguo portal fue
retirado: sus funciones administrativas están integradas en Configuración.

## Ejecutar

Iniciar el backend conforme a `backend/README.md`, con PostgreSQL migrado,
`JWT_SECRET` y un origen web explícito en `CORS_ORIGINS`. Abrir `/dashboard` en el mismo
host y puerto de FastAPI. Por ejemplo, en desarrollo con Uvicorn en localhost:8000,
configurar `CORS_ORIGINS=["http://localhost:8000"]` en el entorno privado y abrir
`http://localhost:8000/dashboard`. No incluir rutas en `CORS_ORIGINS`.

Para el piloto usar HTTPS. Las cookies de renovación siguen siendo Secure,
HttpOnly y SameSite=Strict, sin rebajar la protección existente. Un servidor
estático independiente sirve la portada, pero el dashboard requiere el proxy de API
en el mismo origen. El directorio `web` debe distribuirse junto al backend.

Para enlaces de correo configurar PUBLIC_WEB_URL al origen HTTPS más `/web`.
Las rutas `/web/verificar_email`, `/web/recuperar_password` y `/web/invitacion`
abren las pantallas de verificación, recuperación o Configuración. El token se lee del fragmento, se elimina de la barra de URL
y se utiliza solo al confirmar la acción. Invitaciones requieren sesión y correo
verificado. SMTP real sigue dependiendo de la configuración del despliegue.

## Flujos implementados

- Registro, login web, cierre de sesión, perfil, cambio de contraseña, solicitudes
  y consumo de enlaces de verificación/recuperación, aceptación de invitación.
- Selección de organizaciones e instalaciones autorizadas, con paginación del
  listado. Incorporación de cuentas sin recursos mediante creación de organización.
- Administrador: creación y edición de instalaciones, reservorios, puntos y
  sensores; vinculación y revocación de dispositivos; bajas de infraestructura;
  invitaciones por correo; cambio de roles y activación/desactivación de membresías.
- Consulta de últimas lecturas con origen, unidad, fecha y antigüedad; consulta
  de consumo y comparación real/esperado, historia y pronósticos con fechas UTC.
- Consulta de las primeras 100 alertas del rango. Operador/administrador pueden
  resolver o ignorar. Lector/analista no reciben controles de modificación.
- Exportación CSV de consumo consultado con instalación, origen, rango y unidades;
  neutralización de fórmulas en celdas. No equivale a exportar todas las mediciones.

El endpoint nuevo `GET /api/v1/organizaciones/{org}/instalaciones/{site}/resumen`
reutiliza el control de ámbito de administración para cualquier miembro activo,
exige origen real/simulado y entrega hasta 100 sensores con la última lectura no
totalizadora de reloj válido. Conserva calidad y valor ausente; no presenta una
lectura inválida como normal. No calcula porcentaje de llenado sin geometría.
La marca de una hora es una descripción de antigüedad, no un detector de desconexión.

La web mantiene el acceso en memoria. La recarga restaura un nuevo acceso mediante
la cookie segura y CSRF. No se guardan tokens en localStorage ni sessionStorage.
Las respuestas de vistas
anteriores se descartan al cambiar de selección. La API sigue siendo la autoridad
de permisos aunque se altere el HTML. Operaciones destructivas requieren
confirmación de usuario en la interfaz y conservan la baja lógica del backend.

## Validación y límites

`node web/tests/dashboard-browser.cjs` ejecuta Chrome headless real con respuestas
de API controladas: login, selección de ámbito, consulta vacía, edición de
reservorio, lector sin controles administrativos, logout, escape de texto,
renovación concurrente/CSRF, ausencia de almacenamiento de tokens y ausencia de
desbordamiento horizontal a 390 px. Capturas en `outputs/hito13` a 390 y 1280 px.
Se puede configurar CHROME_PATH si Chrome está instalado en otra ruta.

`backend/tests/test_web.py` comprueba entrega del dashboard, enlaces de correo,
protección de rutas estáticas y delegación de ámbito/parámetros del resumen.
La consulta SQL nueva requiere ensayo adicional con MySQL real; sus pruebas
locales usan un doble del repositorio. Las pruebas de la antigua demo web se
retiraron junto con esa interfaz; los fixtures de backend permanecen.

No se declara validación integral con sensores reales, SMTP externo, MySQL 8.4
o navegadores diferentes de Chrome. Quedan pendientes interfaces de calibraciones
y configuración operativa, revocación de invitaciones, paginación de alertas del
dashboard y comparación simultánea entre instalaciones. No existe control de actuadores en el dashboard.
El cierre integral del MVP requiere esos ensayos y resolver los pendientes de
ingesta identificados en hitos anteriores.
