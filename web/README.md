# Yaku Insight — web

FastAPI sirve esta carpeta junto con `/api/v1` desde el mismo dominio de
Railway. Esto permite conservar las cookies `HttpOnly`, `Secure` y
`SameSite=Strict` sin exponer tokens en `localStorage` ni `sessionStorage`.

## Entradas

- `/`: landing y login.
- `/dashboard`: aplicación autenticada con datos reales de la instalación.
- `/dashboard/configuraciones`: cuenta, organizaciones, instalaciones e inventario.
- `/demo.html`: demostración pública, separada y etiquetada como simulada.
- `portal.html`: interfaz anterior conservada temporalmente para compatibilidad
  con enlaces de correo; ya no es el destino del login.

Al iniciar sesión, la landing abre `/dashboard`. El dashboard restaura la
sesión mediante la cookie segura, obtiene las organizaciones autorizadas y usa
la primera instalación activa. Una cuenta sin organización o instalación ve el
botón **Configurar sistema**, dirigido a `/dashboard/configuraciones`.

El dashboard no solicita URL de API ni tokens manuales y no sustituye datos
ausentes por cifras de demostración. La API sigue siendo la autoridad de
autenticación, permisos y validación.

## Verificación local

Desde la raíz:

```powershell
node web/tests/landing-browser.cjs
node web/tests/portal-browser.cjs
```

La primera prueba verifica landing, login, restauración de sesión, onboarding
del dashboard y acceso a Configuración. La segunda conserva cobertura de la
interfaz anterior mientras sigan existiendo enlaces de correo que la utilizan.
