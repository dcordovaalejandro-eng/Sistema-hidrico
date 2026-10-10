# Migraciones incrementales

La instalación inicial está en `../001_esquema_inicial.sql`.

Orden actual: `002_identidad.sql`, `003_provisionamiento.sql`, `004_trazabilidad.sql`, `005_analytics.sql`, `006_modelos_equipo.sql`, `007_monitoreo_sensores.sql`, `008_feedback_alertas.sql`. Ejecutar mediante `../Invoke-Migrations.ps1` o seleccionar explícitamente el esquema en Workbench antes de ejecutar cada archivo. Detenerse ante el primer error.

Agregar futuras versiones desde la última versión. Incluir precondiciones, cambios, verificación y recuperación; registrar la versión solo al completar la migración. No modificar versiones que ya se hayan aplicado en una instalación del proyecto. Ver recuperación ante fallos parciales en `../README.md`.
