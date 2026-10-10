# Base de datos del Sistema Hídrico

Para instalaciones nuevas en Supabase/PostgreSQL usar
[`supabase/001_schema.sql`](supabase/001_schema.sql) y seguir
[`supabase/README.md`](supabase/README.md). Los scripts de esta carpeta y sus
migraciones 001–006 originales se conservan como historial MySQL y como fuente
del generador; no se ejecutan directamente en Supabase.

## Instalación y evolución hasta 006

Se mantiene `001_esquema_inicial.sql` sin cambios. Ahora existen:

- `migrations/002_identidad.sql`: sesiones, renovaciones, desafíos, invitaciones, correo verificado y límites de intentos.
- `migrations/003_provisionamiento.sql`: inventario previo, activaciones y seriales con comparación binaria.
- `migrations/004_trazabilidad.sql`: reloj desconocido, contexto/origen de alertas, auditoría y progreso analítico.
- `migrations/005_analytics.sql`: ejecuciones baseline con patrones/predicciones versionados y alertas predictivas.
- `migrations/006_modelos_equipo.sql`: catálogo de modelos físicos y asociación de cada serial provisionada. La API requiere esta versión; no la aplica automáticamente.

Resultado esperado: 42 tablas. La versión 005 (41 tablas) fue probada en MySQL 8.0.43; la 006 requiere validación en una base aislada antes de producción. Ver [informe del hito 5](../docs/05_BASE_DATOS_REPRODUCIBLE.md).

### Ejecutor PowerShell

Desde la raíz del proyecto, con aplicaciones/escritores detenidos y una copia comprobada para una actualización:

```powershell
.\database\Invoke-Migrations.ps1 -MysqlExe 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -Mode install -Database sistema_hidrico -DefaultsFile 'C:\ruta\privada\cliente.ini' -MaintenanceConfirmed
```

Adaptar la ruta a la versión instalada. `install` exige una base inexistente y aplica 001–006. Para una base existente usar `-Mode upgrade`. `-Server`, `-Port` y `-User` identifican el destino. El ejecutor detecta versiones aplicadas y se detiene ante errores; nunca elimina una base para reintentar.

El archivo privado `cliente.ini`, fuera del repositorio, contiene una sección `[client]` con la contraseña de la cuenta correspondiente. Restringir sus permisos. No pasar contraseñas en la línea de comandos. El script imprime servidor/versión pero no el contenido del archivo. No usar credenciales administrativas en la futura API.

MySQL Workbench también puede ejecutar los archivos en orden: seleccionar primero el esquema mediante `USE sistema_hidrico;` para las migraciones. Desactivar continuar tras errores. El ejecutor PowerShell es preferible para verificar precondiciones y evitar ejecutar otra vez una migración aplicada.

### Precondiciones y recuperación de fallos

- 002 requiere 001; 003 requiere 002; 004 requiere 003; 005 requiere 004; 006 requiere 005.
- Las rutinas de migración toman un bloqueo nombrado por base para evitar ejecuciones simultáneas. Debe mantenerse una ventana sin escritores; ese bloqueo no detiene la futura API.
- 003 rechaza seriales no canónicas antes de crear tablas; no las renombra automáticamente porque podrían ser identidades MQTT activas.
- 004 rechaza alertas sin origen deducible o con fuentes contradictorias antes de alterar tablas. Resolverlas con evidencia; no asignar `real` por defecto.
- El DDL puede confirmar cambios individualmente. Un error después del primer ALTER no revierte toda la migración.
- Tras un fallo queda `migrar_00N` como señal para inspección. No borrarla y reintentar a ciegas. Si solo falló una precondición, comprobar que no hubo cambios, resolver los datos y eliminar únicamente esa rutina antes de reintentar. Si hubo cambios parciales, restaurar la copia en una base nueva o preparar una reparación explícita.
- No se incluyen migraciones inversas destructivas: recuperación por copia comprobada y cambio controlado del destino de la aplicación.

### Pruebas y respaldo

El siguiente comando y `Backup-Database.ps1` conservan el flujo **MySQL histórico**; no usarlo para Supabase/PostgreSQL:

```powershell
.\database\tests\Test-Database.ps1 -MysqlExe 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -DefaultsFile 'C:\ruta\privada\cliente.ini'
.\database\Backup-Database.ps1 -MysqldumpExe 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe' -Database sistema_hidrico -DefaultsFile 'C:\ruta\privada\cliente.ini' -OutputFile 'D:\respaldos\hidrico_fecha_unica.sql'
```

La prueba crea una base `hidrico_test_*` nueva con fixture simulado, aplica migraciones y comprueba 28 casos. Conserva la base para inspección; no borra datos automáticamente. La fila de alerta con origen `real` usada en una prueba transaccional solo comprueba separación de etiquetas, tiene evidencia `fixture` y se revierte; no es una medición real.

El respaldo rechaza sobrescribir archivos. `mysqldump` escribe directamente el archivo UTF-8, incluye rutinas/triggers y devuelve SHA-256. Un archivo parcial tras error no constituye respaldo válido. La cuenta debe tener permisos de lectura y los permisos necesarios para inspeccionar rutinas, triggers y metadatos; no se crean cuentas automáticamente. No ejecutar cambios DDL durante la copia.

Para restaurar: crear una base nueva UTF-8 vacía, seleccionarla en Workbench y ejecutar el respaldo; no cargarlo sobre una base con tablas. Comprobar versión, conteos, datos y restricciones antes de usarla. No activar la aplicación contra esa base hasta revisar el resultado. Guardar copias fuera del repositorio y del servidor original.

### PostgreSQL/Supabase — copia y ensayo de restauración

Para el backend vigente usa `Backup-Postgres.ps1`, que llama `pg_dump` en formato custom, nunca incluye contraseñas en argumentos, rechaza sobrescrituras, publica el dump después de terminar y escribe un manifiesto SHA-256/bytes. `PGPASSFILE` puede apuntar a un archivo libpq privado con ACL restringida; para destino remoto se exige TLS (`verify-full` por defecto) y la ruta de CA debe configurarse mediante `PGSSLROOTCERT` según libpq. Sólo se permite `SslMode=disable` en loopback. El dump **no está cifrado** (`encrypted=false`): almacenarlo fuera del host en una ubicación cifrada aprobada; el manifiesto detecta alteración, no autentica el origen ni reemplaza cifrado/firma.

```powershell
.\database\Backup-Postgres.ps1 -PgDumpExe 'C:\PostgreSQL\17\bin\pg_dump.exe' `
  -HostName 'db.example.test' -Port 5432 -Database 'yaku_staging' `
  -Username 'backup_reader' -OutputFile 'D:\respaldos\yaku-staging.dump'
```

El ensayo `Restore-PostgresBackup.ps1` comprueba manifiesto, tamaño y hash, rechaza origen=destino, exige host loopback y base destino con prefijo `hidrico_luna_test_`, comprueba que no haya objetos de usuario y usa `pg_restore --exit-on-error` sin `--clean`. Ante error no borra ni vuelve a crear la base; inspeccionarla y descartarla/recrearla manualmente sólo si se confirma que es el entorno desechable correcto. Roles globales, propietarios y ACL no se incluyen en el dump; preparar identidades administradas antes de restaurar y revisar políticas/permisos después.

```powershell
.\database\Restore-PostgresBackup.ps1 -PgRestoreExe 'C:\PostgreSQL\17\bin\pg_restore.exe' `
  -PsqlExe 'C:\PostgreSQL\17\bin\psql.exe' -BackupFile 'D:\respaldos\yaku-staging.dump' `
  -TargetDatabase 'hidrico_luna_test_restore' -Username 'postgres' -HostName '127.0.0.1' `
  -SslMode disable
```

Verificación local 2026-10-10: PostgreSQL 17.11 temporal ligado a `127.0.0.1`, dump custom con manifiesto, restauración en base vacía y lectura de dos filas; un byte añadido al dump fue rechazado por hash y una base con una función preexistente fue rechazada como destino no vacío. El clúster temporal se apagó. Esto valida el procedimiento local, no copia externa cifrada, credenciales/RLS de Supabase, respaldo automático, ventana RPO/RTO ni restauración de producción.

Lo que sigue describe específicamente la versión inicial 001; el estado actualizado es el informe del hito 5.

## Instalación inicial

Archivo: `001_esquema_inicial.sql`. Destino: MySQL 8.4.

1. Abrir el archivo en MySQL Workbench con una cuenta autorizada para crear esquemas.
2. Confirmar que no existe una base llamada `sistema_hidrico`.
3. Ejecutar el script completo, deteniéndose ante cualquier error.
4. Consultar `SELECT * FROM sistema_hidrico.esquema_versiones;`: debe aparecer la versión 001.

El script falla si la base ya existe, para evitar aplicar accidentalmente una instalación inicial sobre datos previos. No elimina bases ni tablas. El DDL no se revierte como una única transacción: ante una ejecución parcial, revisar lo creado antes de reintentar. No usar la opción de continuar ante errores.

Incluye 30 tablas funcionales, una tabla de versiones y catálogos de roles y sectores. No incluye usuarios ni mediciones de ejemplo. Mantiene los módulos de ML, tarifas y actuadores del diseño original; su presencia no implica que esas funcionalidades estén implementadas.

## Evolución

- La versión 001 es la base inicial. Una vez aplicada, conservarla sin cambios.
- Añadir cambios como `migrations/002_descripcion.sql`, `003_descripcion.sql`, etc.
- Cada migración debe indicar versión previa, cambios, tratamiento de datos existentes, verificaciones y recuperación.
- Ejecutar migraciones secuencialmente, con copia de seguridad y prueba previa en desarrollo.
- Registrar la nueva versión en `esquema_versiones` al final, después de verificar el resultado.
- Esta tabla registra versiones; todavía no existe un ejecutor automático de migraciones.
- No reemplazar una base existente ejecutando otra vez el archivo inicial.
- Evitar eliminaciones de columnas hasta adaptar consumidores y migrar sus datos.

## Decisiones y límites

- Web y aplicativo móvil consumen una API común. Ningún cliente se conecta directamente a MySQL.
- Una membresía asigna un rol por usuario y organización. Una persona puede pertenecer a varias organizaciones.
- Las instalaciones representan viviendas, sedes y establecimientos. No se agrega una tabla de sedes redundante.
- Se conserva la estructura y nomenclatura del SQL original.
- Claves foráneas compuestas mantienen coherencia entre instalación, sensor, dispositivo y reservorio.
- Un dispositivo tiene origen real o simulado. Sus mensajes deben coincidir con ese origen. El backend debe impedir cambiarlo después del alta.
- Agregados, perfiles, predicciones, anomalías y costos declaran origen explícito. El pipeline debe comprobarlo y evitar mezclar datos reales y simulados en un mismo resultado. Los modelos declaran por separado el origen del entrenamiento.
- No activar control físico a partir de simulaciones. Los interbloqueos y el estado seguro también deben ejecutarse en el controlador.
- Todas las fechas operativas se almacenan en UTC. La API debe configurar cada conexión a UTC; el SET del script solo afecta su sesión. La zona de la instalación sirve para calendarios y agregaciones locales.
- Se asumen magnitudes físicas no negativas para lecturas válidas o sospechosas. Sensores bidireccionales o presión relativa negativa requieren revisar este contrato.
- Los JSON requieren esquemas versionados y validación en la API.
- Las relaciones de hardware deben conservarse históricamente: no reasignar sensores con lecturas a otros puntos sin diseñar una migración o historial de asignaciones.
- Los roles son internos a cada organización; no representan automáticamente un administrador global.

## Validaciones del backend pendientes

La base garantiza relaciones y algunas reglas locales, pero no sustituye autorización ni reglas entre filas:

- Verificar membresía activa y permisos en cada consulta, revisión, configuración, notificación y orden.
- Comprobar que el modelo sea global autorizado o pertenezca a la organización/instalación objetivo.
- Validar magnitud frente al tipo de sensor; rangos físicos y calibración vigente.
- Evitar solapamientos de calibraciones, tarifas y tramos, incluidos cambios concurrentes. Usar transacciones y bloquear el recurso padre durante esas modificaciones.
- Comprobar duración y alineación de agregados; evitar contar el mismo volumen en distintas fronteras hidráulicas.
- Verificar función suministro del punto facturable, cobertura de tramos y vigencia de tarifas.
- Validar acciones y estados frente al tipo de actuador, permisos, caducidad e interbloqueos.
- Validar intervalos predictivos, horizontes, origen y trazabilidad de las transformaciones.
- No presentar puntajes de riesgo como probabilidades ni como fugas confirmadas sin evidencia.

## Verificación y estado

Revisión estática del esquema; ejecución en MySQL pendiente. No considerar validada esta versión hasta importar y probarla.

Pruebas mínimas antes de usar datos reales:

1. Instalación limpia y presencia de las 31 tablas y catálogos.
2. Rechazo de relaciones entre instalaciones diferentes y mensajes duplicados.
3. Rechazo de mensajes cuyo origen difiere del dispositivo.
4. Rechazo de capacidad negativa, calidad válida sin valor y contador sin época.
5. Rechazo de cierre de alerta incoherente, revisión sin responsable y orden manual sin solicitante.
6. Agregados reales y simulados separados para el mismo punto e intervalo.
7. Pruebas de autorización de la API entre organizaciones.
8. Pruebas de concurrencia en cambios de vigencias, recuperación de copias y futuras migraciones.

Los índices iniciales responden a consultas previsibles; ajustar con consultas reales y EXPLAIN cuando exista carga representativa.
