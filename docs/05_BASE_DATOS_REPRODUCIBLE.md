# Hito 5 — Base de datos reproducible

Estado: SQL y herramientas implementados; pruebas de base de datos realizadas en MySQL 8.0.43. Compatibilidad con el destino MySQL 8.4 pendiente de ejecución. Fecha local del ensayo: 19 de septiembre de 2026 (logs del servidor en UTC: 20 de septiembre).

## Entregables

| Archivo | Resultado |
| --- | --- |
| [002_identidad.sql](../database/migrations/002_identidad.sql) | Cinco tablas de identidad/seguridad y correo verificado. |
| [003_provisionamiento.sql](../database/migrations/003_provisionamiento.sql) | Dos tablas para equipo sin dueño y activación; conserva inventario operativo. |
| [004_trazabilidad.sql](../database/migrations/004_trazabilidad.sql) | Tabla de progreso analítico y mejoras en mensajes, mediciones, alertas y auditoría. |
| [Invoke-Migrations.ps1](../database/Invoke-Migrations.ps1) | Instalación limpia o actualización secuencial, con detención ante error. |
| [Test-Database.ps1](../database/tests/Test-Database.ps1) | Base aislada con fixture histórico y 28 comprobaciones reproducibles. |
| [Backup-Database.ps1](../database/Backup-Database.ps1) | Respaldo sin sobrescritura y hash SHA-256. |
| [Instrucciones](../database/README.md) | Instalación, actualización, precondiciones y recuperación. |

La versión 001 permanece intacta. El esquema final contiene 39 tablas y versiones 001, 002, 003 y 004. No hay nuevas cuentas de producción ni mediciones reales generadas.

## Evidencias obtenidas

Se encontró MySQL 8.0.43 instalado fuera del PATH. Se inicializó una instancia temporal independiente, escuchando solo en 127.0.0.1:33317, con almacenamiento temporal propio. No se usó el servicio MySQL80 del usuario ni sus bases. La instancia de pruebas se apagó al concluir; los archivos se conservan para inspección, fuera del repositorio.

| Ensayo | Resultado |
| --- | --- |
| Instalación 001–004 en base vacía `hidrico_h5_clean` | Correcta, 39 tablas. |
| Actualización con fixture histórico `hidrico_h5_history` | Correcta; lectura, origen de alerta y autoría histórica preservados. |
| Ejecutor sobre versión 004 ya aplicada | No repite migraciones; confirma estado. |
| Batería SQL de integridad | 28 PASS. |
| Repetición con script de pruebas en base aleatoria | 28 PASS. |
| Copia y restauración en `hidrico_h5_restore` | Restauración correcta y 28 PASS sobre la copia. |
| Alerta histórica sin origen deducible | 004 devuelve error 1644 antes de alterar tablas; versión permanece 003 y columna origen no se crea. |

Las 28 comprobaciones cubren conteos/versiones, preservación del histórico, ausencia de activaciones emitidas por migración, correo no verificado artificialmente, fechas de sesión, usuario inexistente, invitación sin actor, serial inválida, origen inconsistente, FK entre instalaciones, duplicados, lecturas inválidas, contador sin época, reloj desconocido, alerta mal cerrada, auditoría sin actor, ventana de intentos, separación de episodios, hash de renovación único y rollback conjunto de alerta/auditoría.

La copia de prueba produjo SHA-256 `8B4B6332CD3387D9C801AA4A82EA7CDF367601DB804E14EBF49EE45FDAEAF5F3`. Es evidencia de ese archivo temporal concreto; futuras copias tendrán otro hash.

## Decisiones y diferencias respecto al diseño

- Seriales deben coincidir con `[A-Z0-9][A-Z0-9._:-]{0,79}`. La migración rechaza identidades antiguas que no cumplen en vez de cambiarlas silenciosamente. Revisar caso por caso con provisionamiento/MQTT antes de continuar.
- La normalización binaria de UUID antiguos se difiere: la validación canónica estará en el contrato IoT. No modificar identificadores históricos sin comprobar su correspondencia con reintentos existentes.
- `equipos_provisionados.creado_en` indica la fecha de incorporación al inventario nuevo, no una fecha de fabricación o alta histórica inventada. Un dispositivo revocado se incorpora revocado en ese momento.
- El origen de alertas históricas se deduce de anomalía o predicción enlazada, exigiendo coincidencia cuando hay ambas. Tipo de predicción histórica se etiqueta como tal; no se infiere una regla que no fue almacenada.
- Actores técnicos antiguos desconocidos se etiquetan `historico_no_identificado` y no se atribuyen a una persona ficticia.
- El backend todavía deberá hacer reclamación/consumo atómicos, verificar correo, revocar sesiones, comprobar permisos y coordinar cursores. Crear tablas no implementa esos comportamientos.

## Límites de validación

No se validaron todavía MySQL 8.4, concurrencia de reclamación/renovación de la futura API, envío de correo, autorización entre usuarios, calibración de sensores, recuperación del proceso analítico bajo carga ni los objetivos de latencia. Las pruebas de SQL no sustituyen esos ensayos. La copia/restauración se verificó funcionalmente; no se certificaron los objetivos de recuperación de cuatro horas bajo un incidente real.

No hay garantías de migración sobre cualquier dato previo: las precondiciones detienen casos ambiguos y requieren revisión. El DDL puede producir commits implícitos; por eso una migración fallida no se trata como transacción global reversible. [Documentación oficial de MySQL sobre DDL atómico](https://dev.mysql.com/doc/refman/8.4/en/atomic-ddl.html).

## Siguiente paso

Se puede avanzar al hito 6 para definir contratos API/IoT usando la versión 004. Antes de desplegar en MySQL 8.4 repetir instalación, actualización y pruebas en esa versión. Las decisiones funcionales pendientes sobre activación e identidad siguen pendientes de aceptación; disponer del soporte SQL no las aprueba automáticamente.
