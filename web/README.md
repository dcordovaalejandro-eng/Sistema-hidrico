# Yaku Insight — web

FastAPI sirve esta carpeta junto con `/api/v1` desde el mismo dominio de
Railway. Esto permite conservar las cookies `HttpOnly`, `Secure` y
`SameSite=Strict` sin exponer tokens en `localStorage` ni `sessionStorage`.

## Entradas

- `/`: landing y login.
- `/dashboard`: aplicación autenticada; el selector de origen permite consultar únicamente datos reales o simulados asociados a las instalaciones autorizadas de la cuenta.
- `/dashboard/configuraciones`: cuenta, organizaciones, instalaciones e inventario.
- `/demo` y `/demo.html`: redirigen al dashboard autenticado con `origen=simulado`; no publican un dashboard de cifras fijas.
- `/verificar-email` y `/restablecer-password`: acciones seguras de correo.
- `/web/invitacion`: abre Configuración para aceptar una invitación autenticada.

Al iniciar sesión, la landing abre `/dashboard`. El dashboard restaura la
sesión mediante la cookie segura, obtiene las organizaciones autorizadas y usa
la primera instalación activa. Una cuenta sin organización o instalación ve el
botón **Configurar sistema**, dirigido a `/dashboard/configuraciones`.

El dashboard no solicita URL de API ni tokens manuales y no sustituye datos
ausentes por cifras de demostración. La fuente simulada usa las mismas
autorizaciones e instalación seleccionada y siempre se etiqueta en la interfaz.
El fixture bajo `data/demo.json` es exclusivamente para pruebas offline y no
alimenta vistas servidas. La API sigue siendo la autoridad de
autenticación, permisos y validación.

La vista operativa obtiene patrones, pronósticos y riesgos con una sola llamada
a `/api/v1/analytics/overview`, que calcula una vez el rango y mantiene el
filtro de variable. Las alertas guardadas se consultan aparte porque usan estado
y paginación persistidos.

El dashboard ofrece un primer corte de selector ES/EN, conserva el idioma como
preferencia local no sensible y actualiza el atributo `lang` del documento.
El tema claro/oscuro también se puede alternar y conservar localmente.
La traducción de mensajes devueltos por la API y de todos los textos de la web
aún no está completa; no declarar la localización del piloto aceptada hasta
cubrirla y revisar idioma y accesibilidad en todos los flujos.

## Verificación local

Desde la raíz:

```powershell
node web/tests/landing-browser.cjs
node web/tests/dashboard-browser.cjs
node web/tests/public-accessibility.cjs
```

La primera prueba verifica landing, login, restauración de sesión, onboarding
del dashboard y acceso a Configuración. La segunda cubre administración,
inventario, invitaciones, calibraciones y configuración operativa integrada.

La auditoria publica carga axe-core en Chrome y revisa WCAG 2.1 A/AA y desbordamiento horizontal en escritorio y movil para landing, historia, como funciona, solicitud de acceso y recuperacion/verificacion de contrasena.
