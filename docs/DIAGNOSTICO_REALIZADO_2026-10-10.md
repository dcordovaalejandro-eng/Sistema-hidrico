# Diagnóstico de lo realizado — 10 de octubre de 2026

## Dictamen

Existe avance sustancial de software e integración local, pero el proyecto sigue siendo un prototipo parcialmente integrado. No está listo para operación desatendida ni para aceptar el piloto. Hay defectos de código abordables localmente; las dependencias externas no explican todos los pendientes.

La cola de firmware está implementada y tiene evidencia previa de compilación, pero no tiene evidencia suficiente de durabilidad o recuperación. La descripción anterior de un bloqueo seguro de transmisión fue demasiado amplia: el código actual no lo aplica en el bucle principal.

## Alcance y evidencia de esta revisión

Revisión estática de firmware, repositorio y motor analítico, procesamiento de contadores, integración tarifaria, internacionalización y documentos de entrega. No se modificó código funcional ni se conectó hardware o producción.

| Comprobación ejecutada ahora | Resultado | Alcance |
|---|---|---|
| Pruebas de analytics, processing, forecast_evaluation, event_evaluation e incident_evaluation_cli | 58 pasan, 2 avisos de deprecación | Pruebas seleccionadas; no equivale a repetir todo el backend |
| `npm test` en mobile | 33/33 pasan | Lógica Node; no demuestra ejecución nativa en Android |
| `node contracts/verify-contracts.cjs` | 66 operaciones, 44 esquemas, 1.151 comprobaciones | Estructura de contratos; no ejecuta endpoints |
| Cambio de calibración en `consumption_from_counters` | Reproducido: produce 100 L con calibraciones 1 y 2 y el mismo epoch | Fixture artificial, sin base de datos ni campo |

El primer intento de pruebas backend falló durante colección porque la configuración local de esquema no coincide con el literal 009. Repetir con `EXPECTED_SCHEMA_VERSION=009` permitió ejecutar las 58 pruebas. No se inspeccionaron ni alteraron secretos. C: tiene cero bytes libres; D: conserva espacio. Los resultados históricos de 158 pruebas backend, Chrome/Axe, PostgreSQL y builds se conservan como evidencia anterior, no como pruebas repetidas en este diagnóstico.

## Hallazgos priorizados

### 1. Alta: el cursor puede avanzar sin actualizar el mensaje pendiente

En `hardware/firmware/src/main.cpp`, `spoolRemoveHead()` persiste el nuevo cursor antes de abrir de nuevo el archivo. Si esa apertura falla, devuelve false después de haber avanzado. `loop()` conserva entonces el payload anterior. Un nuevo ACK de ese mismo payload podría hacer que `spoolRemoveHead()` avance sobre el siguiente registro, porque no revalida su identidad contra el ACK. Riesgo de saltar telemetría no confirmada. Hallazgo por secuencia de código; falta inyección de fallo para probarlo en ejecución.

Corrección necesaria: separar resultado de confirmación de resultado de mantenimiento, asociar el ACK a una identidad y posición inmutables, y verificar esa identidad al avanzar. Probar errores antes y después de cada escritura/rename/apertura.

### 2. Alta: cola llena puede bloquear los ACK válidos

`createPendingMessage()` usa la variable global `pendingSequence` para construir una muestra nueva. Cuando `spoolAppend()` falla por límite, la deja vacía, aunque `pendingPayload` siga conteniendo la cabecera antigua. `clearPendingAfterApplicationAck()` exige que el ACK coincida con esa secuencia. Con la cola llena, las nuevas capturas siguen fallando y el registro pendiente puede dejar de ser confirmable.

Corrección necesaria: separar identidad de captura e identidad en vuelo; un fallo de captura nunca debe alterar el mensaje pendiente. Ensayar cola llena y posterior recuperación.

### 3. Alta: bloqueo de microSD y concurrencia incompletos

El control `!spoolReady || spoolBlocked` está en `setup()`, pero `loop()` sólo comprueba la configuración. Retornar de setup no detiene el loop de Arduino; el código puede iniciar MQTT aun cuando setup dejó los tópicos sin preparar. Además, callback MQTT y loop acceden a objetos String compartidos y a una bandera de ACK sin un mecanismo que serialice la transición de cabecera. `volatile` no protege esos objetos ni vincula el ACK con el registro.

Corrección necesaria: validar el estado operativo en loop y entregar ACK mediante una cola de eventos con identidad, procesada por un único propietario del estado.

### 4. Alta: persistencia compilada, recuperación insuficientemente probada

`saveCursor()` sólo rechaza escrituras de cero bytes; una escritura parcial positiva puede promocionarse como cursor válido. No hay checksum/generación del cursor ni validación de que apunte a un límite de registro. `readStringUntil()` tampoco limita el tamaño de una línea corrupta. La compactación es síncrona y copia byte a byte: falta medir cuánto bloquea la captura con backlog grande. No se encontraron pruebas propias de la cola bajo `hardware/firmware`.

Corrección necesaria: validar escritura completa y lectura posterior, versionar/proteger metadatos, acotar lecturas y probar corrupción y reinicios con un adaptador de almacenamiento. La placa será necesaria para validar FAT/microSD y cortes eléctricos, pero esas pruebas de lógica sí son abordables localmente.

### 5. Alta: causalidad temporal incompleta en la consulta analítica en línea

`backend/app/repositories/analytics.py:dataset` selecciona por `capturado_en`, pero no filtra `mensajes_iot.recibido_en` respecto del corte ni conserva esa disponibilidad en las filas. Una consulta retrospectiva puede incluir mediciones que llegaron después del instante consultado. El backtest interno del motor recibe una serie ya reconstruida y no filtra disponibilidad por cada origen histórico. Esto puede favorecer métricas retrospectivas con backfills. El pipeline offline sí tiene lógica as-of; no debe extrapolarse esa garantía a la ruta en línea.

Corrección necesaria: conservar disponibilidad y evaluarla en cada corte histórico, incluidos agregados. Añadir casos con captura anterior y recepción posterior al pronóstico.

### 6. Alta: incoherencia de calibración online/offline

`backend/app/services/analytics/features.py:consumption_from_counters` compara epoch, pero no `calibracion_id`. `processing.py` sí corta la integración cuando cambia la calibración. Reproducción actual: contador 100 L a las 00:00 con calibración 1 y 200 L a las 01:00 con calibración 2, mismo epoch; el cálculo en línea devuelve 100 L y cobertura 1.0. El resultado puede introducir un salto de calibración en el consumo y en sus pronósticos.

Corrección necesaria: unificar contrato y transformación de cambios de calibración/epoch; comprobar paridad con fixtures compartidos.

### 7. Media: internacionalización incompleta y causa localizada

La portada no carga i18n. El intento anterior de activar el selector tiene una causa concreta: `web/i18n.js` usa `header.insertBefore(button, anchor)`, aunque el nav de la portada está dentro de `.header-inner`, no es hijo directo del header. Esa operación falla al habilitarla en esa estructura. Historia y cómo-funciona siguen en español. Es trabajo local pendiente.

### 8. Entrega y operación pendientes

La matriz conserva pendientes de roles globales, planes 2/5/10, baja/purga y administración. El motor tarifario rechaza volúmenes pronosticados manuales y rotula escenarios no verificados; aún no existe el flujo automático pronóstico–medidor–ciclo–costo. Android tiene APK de prueba con firma debug y pruebas de lógica, sin aceptación física. La auditoría npm previa registró 70 hallazgos (42 altos, 2 críticos); no se repitió en esta revisión y requiere clasificación/remediación, sin asumir que todos sean explotables en producción.

Git registra 137 entradas pendientes (archivos modificados y sin seguimiento); la magnitud no acredita calidad ni permite atribuir todos los cambios a esta ejecución. Los documentos conservan texto con codificación dañada y cifras históricas que deben distinguirse del corte actual.

## Estado del efecto predictivo

Hay pronósticos 6/12/24 h, baseline horario y filtro de tendencia, bandas declaradas heurísticas, evaluación temporal offline, tratamiento de eventos y presentación web/móvil. El árbol que ganó en el experimento sintético no es por ello el modelo servido. La ruta en línea conserva el baseline o candidato según su filtro; las bandas no están calibradas en campo.

Los resultados H11 son simulación y validación técnica. No demuestran 90 % de acierto, anticipación de fugas reales ni ahorro causado por recomendaciones. Además de recopilar telemetría calibrada y eventos adjudicados, deben corregirse primero las brechas temporales y de calibración anteriores.

## Orden recomendado de continuación

1. Reparar y probar transiciones de cursor/ACK, cola llena, corrupción y concurrencia del firmware en un entorno local con inyección de fallos.
2. Unificar disponibilidad temporal y calibración online/offline; repetir las pruebas predictivas afectadas.
3. Cerrar traducción y corregir documentación; dividir el trabajo pendiente en cambios revisables, preservando archivos ajenos.
4. Resolver decisiones de roles, planes y retención y completar los flujos correspondientes.
5. Ejecutar staging, dispositivo Android, broker y bancada; después iniciar captura física calibrada y evaluación con prueba final sellada.

La prioridad inmediata es consolidar la fiabilidad de lo implementado. No se cambia el 0/100 de aceptación del piloto: ese indicador exige cierre completo de cada capacidad y no mide porcentaje de código escrito.

## Corrección de consumo ante cambio de calibración — 10 de octubre de 2026

Se corrigió `analytics/features.py`: no integra deltas entre calibraciones distintas, incluida la transición entre referencia ausente y presente. La hora que pierde un intervalo no se presenta con cobertura completa; los intervalos posteriores estables se recuperan normalmente. Se incrementó la versión de cálculo a `deltas-v2`. Las lecturas históricas sin referencia en ambos extremos conservan el comportamiento previo; esto no certifica su calibración física.

Verificación: `EXPECTED_SCHEMA_VERSION=009`, TEMP/TMP en D:, `python -m pytest tests/test_counter_calibration.py tests/test_analytics.py tests/test_processing.py -q -p no:cacheprovider`: **46 aprobadas, 2 advertencias de deprecación**. Cuatro regresiones nuevas cubren cambio de ID, alta/baja de referencia y cambio intrahorario. No se reescribieron resultados históricos persistidos. El hallazgo 6 del diagnóstico queda corregido en código para nuevas derivaciones; la disponibilidad temporal online, firmware y aceptación física siguen pendientes. Siguiente acción: conservar y filtrar disponibilidad por origen en la ruta analítica online.

## Disponibilidad temporal online — 10 de octubre de 2026

La consulta analítica ahora conserva `available_at` y filtra mensajes por `recibido_en <= hasta`, y agregados por `actualizado_en <= hasta`. Los consumos derivados propagan la máxima disponibilidad de sus lecturas contribuyentes. El motor descarta filas posteriores al corte y, en cada origen de backtest, admite solamente horas cuyos contribuyentes estaban disponibles; conserva un sufijo continuo de al menos 48 horas y exige la última hora del origen. Una carga masiva tardía no puede generar una validación retrospectiva ficticia. No se interpolan los huecos ni se reconstruyen parcialmente buckets tardíos.

Verificación: 53 pruebas aprobadas de availability, calibración, analytics, processing y scheduled; además 1 prueba de integración PGlite aprobada con ingesta HTTP y consulta antes/después de la recepción. Dos advertencias de deprecación en ambas ejecuciones. Configuración de prueba: EXPECTED_SCHEMA_VERSION=009, TEMP/TMP en D:, HIDRICO_TEST_PGLITE=1 únicamente para integración. No se usó producción.

Límites: los agregados mutables sólo conservan su versión actual; el filtro por actualizado_en es conservador y no recupera versiones históricas. Los adaptadores históricos sin available_at mantienen compatibilidad usando cierre de hora como disponibilidad supuesta; no deben emplearse como evidencia as-of real. La prueba de integración verifica lecturas; falta extender evidencia de integración a actualización de agregados y al worker completo. No se recalcularon ejecuciones persistidas. Pendientes siguientes: revisar esos casos de integración y después las transiciones de persistencia/ACK del firmware. No se acepta CAP-13 ni el piloto con estas pruebas.
