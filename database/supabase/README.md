# Supabase PostgreSQL

`001_schema.sql` instala desde cero el esquema funcional equivalente a las
migraciones 001–009. Es transaccional, fija UTC, conserva claves y validaciones,
activa Row Level Security sin políticas públicas y carga únicamente los catálogos
de roles y sectores.

## Crear una base nueva

1. Crear el proyecto en Supabase.
2. Abrir **SQL Editor**, pegar `001_schema.sql` y ejecutarlo una sola vez.
3. Confirmar que esta consulta devuelve `001` a `007`:

```sql
SELECT version FROM esquema_versiones ORDER BY version;
```

El backend debe conectarse con el usuario propietario `postgres` mediante la URL
que entrega **Connect**. Para Railway se recomienda el **Session pooler**, puerto
5432, con `sslmode=require`. El navegador no recibe esta URL ni credenciales de
Supabase.

## Seguridad y datos existentes

RLS queda habilitado y sin políticas, por lo que `anon` y `authenticated` no
pueden consultar las tablas mediante la Data API. FastAPI sigue siendo la única
interfaz pública y se conecta como propietario.

Este archivo crea una base vacía: no transfiere filas desde MySQL. Si hay datos
reales, detener escritores y ejecutar una migración ETL verificada por tabla,
preservando IDs y ajustando después las secuencias de identidad. No importar un
`mysqldump` directamente en PostgreSQL.

`build_schema.py` regenera el archivo a partir del DDL histórico MySQL. Después de
cambiar las migraciones fuente:

```powershell
python database\supabase\build_schema.py
```

Para una base existente en 006, aplicar una sola vez
`002_alertas_sin_probabilidad_heuristica.sql` con una cuenta propietaria antes
de desplegar el backend 007. La transacción toma el mismo bloqueo que la creación
del esquema, exige versión 006, permite `NULL` en `probabilidad`, convierte en
nulos los porcentajes heurísticos ya persistidos y registra 007. No elimina
alertas ni datos de evidencia. Ensayar primero en una copia aislada.


## Preparar la auditoria del modelo de cuentas

`preflight_roles_globales.sql` es un diagnostico de solo lectura para preparar el
cambio desde membresias con roles por organizacion hacia los roles globales del
plan. Ejecutarlo unicamente en una copia aislada del esquema actual y revisar
las cinco consultas antes de disenar una migracion. Muestra el conteo de
administradores y sus candidatos para cada organizacion, cuentas mixtas
hogar/organizacion, cuentas vinculadas a varias organizaciones, usuarios activos
sin vinculo y el recuento de roles heredados. Un candidato unico no prueba
titularidad. El diagnostico no fusiona cuentas ni eleva a nadie; cada caso
requiere una resolucion explicita antes de migrar.

Los ensayos SQL reproducibles en PostgreSQL WASM estan en `tests/`:

```powershell
cd database\supabase\tests
npm ci
npm test
```

Verifican la instalacion limpia 001-009, las actualizaciones 006-007 y 007-008 y 008-009 con retencion
de evidencia y valores calibrados, el rechazo de version incorrecta con rollback
y el preflight sin escrituras. Son pruebas en memoria; no sustituyen el ensayo
contra un servidor PostgreSQL/Supabase aislado.
