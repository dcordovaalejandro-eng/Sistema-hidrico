# Yaku Insight — web

En el despliegue Railway + Supabase, FastAPI sirve también esta carpeta en el
dominio público, de modo que el portal y `/api/v1` conservan el mismo origen y
las cookies `SameSite=Strict` funcionan. Cloudflare Pages puede mantenerse para
una portada separada, pero no puede reenviar `/api` a un dominio Railway externo
mediante `_redirects`; la arquitectura recomendada está en
[`docs/DESPLIEGUE_RAILWAY_SUPABASE.md`](../docs/DESPLIEGUE_RAILWAY_SUPABASE.md).

`index.html` es la portada, `dashboard.html` es la demostración pública completa y `portal.html` es la aplicación autenticada. Cloudflare sirve el dashboard en `/dashboard`. La demostración usa datos simulados reproducibles, los identifica de forma visible y no crea sesiones reales. El portal permanece separado y consulta únicamente datos reales.

## Cloudflare Pages

Sin comando de build: si la raíz del proyecto Cloudflare es el repositorio, usa `web` como directorio de salida; si la raíz es `web`, publica `.`. El portal consume `/api/v1` en el mismo origen. La portada estática puede publicarse sola, pero login, organizaciones, mediciones y alertas no funcionarán hasta conectar FastAPI y MySQL detrás de ese origen. No se incluyen credenciales en la web.

## Flujo

Registro y acceso → crear o elegir organización → crear o elegir instalación → vincular dispositivo cuando esté disponible. Infraestructura permite ver dispositivos, reservorios, puntos, sensores, calibraciones y versiones de configuración. Organización permite gestionar miembros e invitaciones. Resumen consulta exclusivamente el origen `real` y muestra estado vacío cuando no hay mediciones; nunca rellena cifras de muestra. Los incidentes y notificaciones web se consultan en la instalación seleccionada. Administrador y operador pueden atender incidentes.

La nueva configuración conserva por defecto reglas y umbrales de la versión más reciente, pero crea otra versión. Las calibraciones tienen vigencia y no reemplazan el histórico. El servidor vuelve a validar permisos y parámetros; la interfaz no es la barrera de seguridad.

## Verificación local

Desde la raíz:

```powershell
node web/tests/landing-browser.cjs
node web/tests/portal-browser.cjs
```

Las respuestas de API simuladas se usan sólo dentro de la prueba del portal. El dashboard público permite explorar sus vistas con cifras ilustrativas sin crear una sesión. Para probar el portal con datos y sesiones reales, servirlo desde FastAPI en `/web/portal.html` con una base de pruebas migrada y SMTP de ensayo.
