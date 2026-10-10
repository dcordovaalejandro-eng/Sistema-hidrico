# Informe de estado del piloto â€” Yaku Insight / HidroSense

**Corte:** 10 de octubre de 2026  
**PropÃ³sito:** consolidar evidencia reproducible y brechas contra [`PLAN_DE_ACCION.md`](../PLAN_DE_ACCION.md) y [`SUPER_PROMPT_LUNA.md`](../SUPER_PROMPT_LUNA.md).  
**Estado:** software parcialmente integrado; piloto no aceptado.

## DecisiÃ³n de estado

La matriz conserva un denominador fijo de **100 puntos** y registra **0/100 capacidades aceptadas** porque ninguna fila completa sus criterios de cierre; no representa el porcentaje de cÃ³digo implementado. La evidencia de software que sigue es Ãºtil para revisar y preparar integraciÃ³n, pero no sustituye aceptaciÃ³n del piloto. NingÃºn componente de hardware estÃ¡ instalado ni transmitiendo mediciones fÃ­sicas.

## Evidencia reproducible

| Ãrea | Resultado verificado | Alcance y lÃ­mite |
|---|---|---|
| Backend | `pytest -q`: **158 aprobadas, 38 omitidas, 2 advertencias** | Las omitidas dependen de integraciones externas/configuradas; no cuentan como aprobadas. PostgreSQL 17.11 se probÃ³ en loopback desechable. |
| Web | Smoke, marca, analÃ­tica, demo, Chrome landing y dashboard, y auditorÃ­a pÃºblica pasan | Siete rutas pÃºblicas en Chrome desktop 1440Ã—900 y mÃ³vil 390Ã—844: **22 estados**, cero violaciones Axe WCAG 2.1 A/AA y cero overflow horizontal. No sustituye lector de pantalla ni QA exhaustivo. |
| Android | Suite Node: **33/33**; APK release local creado | [APK de prueba](../mobile/dist/yaku-insight-pilot.apk), 84.160.448 bytes, SHA-256 `D8498FC3578D70E179EC63D61F4ED0DEA91168FD7DBD3E474AAB3B8183BA1019`. Firma Android Debug y zipalign vÃ¡lidos; manifiesto contiene CAMERA, no RECORD_AUDIO. La pantalla Android muestra serie historica y pronosticada con corte, horizonte y banda; suite Node pasa 33/33. La cache offline compacta usa SecureStore por usuario/sede, caduca en 24 h, se borra al cerrar sesion y muestra hora de sincronizacion; aun falta validacion en dispositivo. No instalado ni aceptado en dispositivo. |
| Contratos | **66 operaciones, 44 esquemas, 1.151 comprobaciones estructurales** | El verificador no ejecuta endpoints ni demuestra reglas de negocio. |
| PredicciÃ³n | Backtest v3 sobre 30 series y seis semanas sintÃ©ticas H11; **90/90** combinaciones serie-horizonte evaluadas | Ãrbol ganÃ³ MAE de validaciÃ³n en 80/90 combinaciones sintÃ©ticas. Bandas 80/95 % muestran descalibraciÃ³n en algunos cortes; no son probabilidad de campo. No se publicÃ³ precisiÃ³n real ni se promoviÃ³ el modelo. |
| Alertas por evento | Evaluador offline y fixtures: **8/8** | Exige ledger independiente de eventos, universo completo de alertas y cobertura temporal. Sin esos datos no hay recall/precision de campo. |
| Respaldo | Dump custom + hash/manifiesto, restauraciÃ³n aislada y rechazos negativos probados en PostgreSQL 17.11 | No verifica almacenamiento externo cifrado, recuperaciÃ³n administrada ni objetivos RPO/RTO. |

Comandos principales (PowerShell, desde la raÃ­z):

```powershell
$env:EXPECTED_SCHEMA_VERSION='009'; $env:TEMP='D:\temp'; $env:TMP='D:\temp'
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q --basetemp=D:\temp\luna-report-pytest
Pop-Location

$env:TEMP='D:\temp'; $env:TMP='D:\temp'; $env:npm_config_cache='D:\temp\npm-cache'
Push-Location mobile
npm test
Pop-Location

node contracts/verify-contracts.cjs
node web/tests/smoke.cjs
node web/tests/brand.cjs
node web/tests/analytics.cjs
node web/tests/demo.cjs
node web/tests/landing-browser.cjs
node web/tests/dashboard-browser.cjs
node web/tests/public-accessibility.cjs
```

En la repeticiÃ³n del 10 de octubre, C: se quedÃ³ sin espacio durante el primer intento mÃ³vil; al mover temporales y cachÃ© npm a D:, la suite terminÃ³ **23/23**. El resultado fallido por ENOSPC no se contÃ³ como prueba.

## Bloqueos que impiden aceptar el piloto

1. **Identidad, derechos y retenciÃ³n:** decisiones sin resolver sobre asignaciÃ³n de roles globales y planes; desactivaciÃ³n/purga exige definir recursos compartidos, retenciÃ³n y anonimizaciÃ³n de auditorÃ­a.
2. **Infraestructura:** falta staging PostgreSQL/Supabase con TLS/RLS, destino de despliegue y recuperaciÃ³n administrada; la prueba local es loopback.
3. **Android:** falta dispositivo/emulador Android 11+, cuenta autorizada y API de staging para instalar el APK, escanear QR y probar sesiÃ³n y red.
4. **IoT y hardware:** falta broker MQTT de staging con TLS/ACL, credenciales de ensayo, dispositivo y sensores fisicos, patron de calibracion y sitio aprobado. El firmware ya compila con una cola FIFO en microSD; aun falta probar reinicio, cortes, corrupcion, capacidad y ACK en placa.
5. **Efecto predictivo:** hacen falta seis a ocho semanas de telemetrÃ­a real calibrada, ledger adjudicado de eventos y cobertura observada; ademÃ¡s de corte temporal sellado y criterio estadÃ­stico aprobado.
6. **Producto y operaciÃ³n:** push/correo necesitan proveedor y destinatarios de prueba; quedan tarifa y recibos autorizados, offline/sincronizaciÃ³n, carga, monitoreo, UPS/copias externas, OTA, control de actuadores, informe de campo y presentaciÃ³n final.

## Secuencia de aceptaciÃ³n pendiente

Conseguir staging y cuentas de prueba autorizadas; completar pruebas de migraciÃ³n, RLS/TLS, permisos y restauraciÃ³n. Luego instalar y probar el APK en Android 11+ y levantar el broker aislado para ejecutar integraciÃ³n TLS/ACL/QoS y escenarios de reconexiÃ³n. En paralelo, iniciar captura fÃ­sica de solo lectura con calibraciÃ³n y adjudicaciÃ³n de eventos; mantener el periodo final sellado. Aceptar el piloto Ãºnicamente despuÃ©s de las puertas P0 y de evidenciar al menos 80 % del alcance comercial ponderado en la matriz sin modificar sus pesos.

## Fuentes de detalle

- [Matriz de capacidades](MATRIZ_CAPACIDADES.md), pesos fijos y pruebas de cierre.
- [ValidaciÃ³n predictiva](VALIDACION_PREDICTIVA.md), backtest, incertidumbre y protocolo por eventos.
- [Bloqueos y decisiones](BLOQUEOS_Y_DECISIONES.md), entrada externa mÃ­nima por dependencia.
- [BitÃ¡cora de ejecuciÃ³n](EJECUCION_LUNA.md), comandos y cambios por fecha.
- [Firmware HidroSense](../hardware/firmware/README.md), lÃ­mites de la base actual.


**Entrega de presentacion:** el PPTX sigue pendiente. La skill local exige el runtime empaquetado de `@oai/artifact-tool`; su cargador no esta expuesto en esta sesion y el paquete no aparece en la cache de la skill inspeccionada. No se instalo un sustituto ni se declaro un deck sin renderizar/validar.
