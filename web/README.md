# Yaku Insight — web

`index.html` es la portada y `portal.html` es la aplicación autenticada. El antiguo dashboard de demostración ya no se publica: `/dashboard` y `/dashboard.html` redirigen al portal. Los archivos y datos simulados de esa interfaz se retiraron de `web/`; los fixtures sintéticos de `backend/` permanecen sólo para pruebas técnicas.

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

Estas pruebas usan API simulada sólo dentro del test de navegador; la web publicada no tiene modo demo. Para probar el portal con datos y sesiones reales, servirlo desde FastAPI en `/web/portal.html` con una base de pruebas migrada y SMTP de ensayo.
