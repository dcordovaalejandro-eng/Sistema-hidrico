# Despliegue con Railway, Supabase y Cloudflare

## Arquitectura

Cloudflare conserva DNS, proxy y protección. Railway ejecuta FastAPI y sirve
`web/` bajo el mismo origen. Supabase aporta PostgreSQL; Supabase Auth no se usa,
porque el backend conserva JWT, cookies seguras, sesiones, roles e invitaciones.

## 1. Supabase

Crear un proyecto vacío y ejecutar `database/supabase/001_schema.sql` desde SQL
Editor. En **Connect**, copiar la URL del **Session pooler** (puerto 5432),
reemplazar la contraseña y añadir `?sslmode=require` si no aparece. Los caracteres
reservados de la contraseña deben estar codificados para una URL.

## 2. Railway

Crear un proyecto desde el repositorio. El `Dockerfile` de la raíz construye el
servicio sin configuración adicional. Definir estas variables en el servicio:

```env
APP_ENV=pilot
DATABASE_URL=postgresql://postgres.PROJECT_REF:PASSWORD@POOLER_HOST:5432/postgres?sslmode=require
JWT_SECRET=SECRETO_ALEATORIO_DE_AL_MENOS_32_BYTES
DIAGNOSTICS_TOKEN=TOKEN_ALEATORIO_DE_OPERACION
CORS_ORIGINS=["https://app.example.com"]
PUBLIC_WEB_URL=https://app.example.com/web
```

Railway proporciona `PORT`; no definirlo manualmente. Configurar el healthcheck
como `/health/live`. Después del primer despliegue, generar temporalmente un
dominio Railway y comprobar:

```text
GET /health/live       -> 200
GET /                  -> portada
GET /dashboard         -> dashboard autenticado
```

`/health/ready` también consulta PostgreSQL, pero requiere
`X-Diagnostics-Token`; por eso no se usa como healthcheck público de Railway.

## 3. Analítica automática

Crear un segundo servicio desde la misma imagen y sobrescribir su comando de
inicio en Railway:

```text
python scripts/run_analytics.py --interval-seconds 300
```

Debe compartir las mismas variables del servicio web. El bloqueo asesorio de
PostgreSQL impide que dos instancias ejecuten la misma pasada simultáneamente.

## 4. Cloudflare

En Railway, agregar `app.example.com` como Custom Domain. Copiar a Cloudflare los
registros CNAME y TXT que Railway muestre; ambos son obligatorios. Activar el proxy
naranja para el CNAME y configurar SSL/TLS en modo **Full**. No usar Flexible.

Cuando Railway confirme el dominio, establecer `CORS_ORIGINS` y `PUBLIC_WEB_URL`
con el dominio definitivo y desplegar otra vez. La web y `/api/v1` compartirán
origen, requisito del flujo actual de cookies `SameSite=Strict`.

## Límites de esta fase

El esquema y el código quedan preparados para una base Supabase nueva. La copia
de datos MySQL existentes, SMTP real, credenciales de dispositivos y dominio
definitivo requieren valores externos y deben validarse antes de producción.
