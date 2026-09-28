# Supabase PostgreSQL

`001_schema.sql` instala desde cero el esquema funcional equivalente a las
migraciones 001–006. Es transaccional, fija UTC, conserva claves y validaciones,
activa Row Level Security sin políticas públicas y carga únicamente los catálogos
de roles y sectores.

## Crear una base nueva

1. Crear el proyecto en Supabase.
2. Abrir **SQL Editor**, pegar `001_schema.sql` y ejecutarlo una sola vez.
3. Confirmar que esta consulta devuelve `001` a `006`:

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
