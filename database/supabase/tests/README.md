# SQL y pruebas de integración locales

La suite `npm test` valida el esquema Supabase/PostgreSQL 001–009 y los upgrades 006–007, 007–008 y 008–009 mediante PGlite en memoria.

Para ejecutar también el endpoint Python de ingesta contra PostgreSQL por protocolo:

```powershell
npm ci --prefix database/supabase/tests
Push-Location backend
$env:HIDRICO_TEST_PGLITE = '1'
$env:EXPECTED_SCHEMA_VERSION = '009'
.\.venv\Scripts\python.exe -m pytest tests/test_postgresql_wire.py -q
$testCode = $LASTEXITCODE
Remove-Item Env:HIDRICO_TEST_PGLITE
Remove-Item Env:EXPECTED_SCHEMA_VERSION
Pop-Location
if ($testCode -ne 0) { exit $testCode }
```

El fixture inicia un servidor local temporal de `@electric-sql/pglite-socket`, carga `001_schema.sql`, deja que la aplicación use Psycopg y cierra el proceso al terminar. La dirección se liga sólo a `127.0.0.1`; el puerto se elige libre en cada ejecución. El adaptador no ofrece TLS y usa un PostgreSQL embebido de una sola base/conexión multiplexada: estos casos prueban el servicio Python, SQL de ingesta y transacciones contra PGlite, pero **no sustituyen** la prueba en PostgreSQL/Supabase nativo ni verifican MQTT/TLS, el broker, RLS de Supabase o carga concurrente.

No uses esta configuración para datos reales ni la expongas fuera de loopback.
