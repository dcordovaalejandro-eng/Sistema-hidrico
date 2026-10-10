# Hito 12 — Procesamiento analítico reproducible

Implementado en `backend/app/services/analytics/processing.py`, accesible también
como `build_pipeline` desde `analytics/pipeline.py`. Prepara agregaciones por
minuto, hora y día, indicadores de cobertura/calidad y datasets independientes
para pronóstico horario y detección de anomalías. No entrena modelos ni modifica
la base de datos. El motor que atiende actualmente el panel conserva su versión;
estos artefactos sirven para experimentos reproducibles de los hitos siguientes.

## Ejecutar desde backend

```powershell
.\.venv\Scripts\python.exe scripts/build_analytics_dataset.py --source fixtures/hito11 --output ../outputs/hito12
```

El destino debe ser nuevo. Se verifica SHA-256 del archivo de mensajes contra su
manifiesto antes de procesarlo. El adaptador acepta únicamente el formato del
generador H11 versión 1.0.0, con origen simulado e identidades de su inventario.
Las etiquetas de escenarios no entran al procesamiento ni a las features.

La muestra H11 de un día genera 30 series independientes y 720 filas horarias
por dataset. No contiene 24 horas previas para crear ejemplos de pronóstico
aptos: estos quedan marcados `apto=false`. Para disponer de historia suficiente:

```powershell
.\.venv\Scripts\python.exe scripts/generate_simulation.py --output fixtures/hito11-semana
.\.venv\Scripts\python.exe scripts/build_analytics_dataset.py --source fixtures/hito11-semana --output ../outputs/hito12-semana
```

## Contrato de entrada y limpieza

La función Python recibe filas con `instalacion_id`, `origen`, `punto_id`,
`sensor_id`, `variable`, `timestamp`, `valor`, `calidad` y `contador_epoch`
para totalizadores; opcionalmente `calibracion_id`. Las series se separan por
las cinco primeras columnas, incluyendo instalación y origen. No se suman
sensores redundantes ni se mezclan datos reales con simulados.

Se exige ventana explícita de días completos de Lima, 05:00 UTC a 05:00 UTC,
entre 1 y 42 días para permitir backtests de seis semanas. La cadencia es
conocida y fija por lote, de 1 a 3600 segundos
y divisora de una hora. Si las series tienen cadencias diferentes se ejecutan
lotes separados. Timestamps requieren zona horaria y se convierten a UTC.
Entradas fuera de la cuadrícula o ventana, fecha desconocida o identidad
incompleta quedan en el informe de rechazos. No se adivina la zona de fechas
SQL sin zona: el adaptador debe asignarles UTC explícitamente.

Solo valores numéricos finitos no negativos con calidad `valida` se usan en
los cálculos; pH se limita a 0–14. Valores sospechosos, inválidos o ausentes
preservan el hueco de su serie y se contabilizan como no utilizables. Límites
propios de cada sensor/calibración corresponden a la ingesta; el pipeline no
afirma revalidarlos sin ese inventario. Duplicados normalizados idénticos se
cuentan una vez; dos valores incompatibles en el mismo timestamp detienen el
lote en lugar de elegir uno arbitrariamente.

Máximos: un millón de lecturas y un millón de intervalos agregados. El adaptador
de archivos limita mensajes a 100 MiB por lote. Exceso produce error, nunca
truncamiento. El CLI permite repetir `--granularidad`: por defecto conserva
minuto/hora/d?a; en backtests extensos se puede usar `--granularidad hora
--granularidad dia` para preservar forecasting horario y reducir intervalos.
El pipeline exige incluir `hora` cuando se seleccionan granularidades. No se generan series sin ninguna identidad observable; una serie
identificada solo con lecturas inválidas sí conserva todos sus huecos.

## Agregación y cobertura

| Tipo | Cálculo | Cobertura |
| --- | --- | --- |
| Caudal, nivel, presión, pH, turbidez | Media de muestras válidas de cada intervalo | Slots válidos / slots esperados según cadencia explícita. No garantiza continuidad física. |
| Contador → consumo en litros | Deltas entre lecturas consecutivas, misma época y calibración, distancia exactamente igual a la cadencia | Segundos con delta utilizable / duración del intervalo. |

La ventana es `[inicio, fin)` para muestras; el contador admite además la
lectura de frontera en `fin` para cerrar el último delta. Un delta negativo,
cambio de época/calibración, lectura inválida o hueco interrumpe el cálculo;
no se distribuye el volumen acumulado a través de un fallo.

Los deltas que cruzan una frontera se prorratean por duración, asumiendo caudal
uniforme dentro del segmento; se identifican como `estimado` cuando el intervalo
completo se cubre mediante ese prorrateo. Este supuesto es especialmente relevante
al bajar contadores horarios a minutos: no representa precisión medida por minuto.
Los consumos parciales conservan únicamente el volumen observado, sin extrapolarlo.

Cada agregado incluye unidad, inicio/fin UTC, método, versión y calidad:
`completo`, `estimado`, `parcial`, `sin_datos` o `sin_resolucion`. Los huecos
presentan `valor=null`, nunca cero. Para muestras más lentas que un minuto,
los minutos sin un slot esperado tienen cobertura nula (`null`) y calidad
`sin_resolucion`; no se inventan observaciones intermedias.

El adaptador H11 interpreta su caudal como media del intervalo que termina
en el timestamp y lo desplaza al inicio de ese intervalo; omite la muestra
inicial de caudal usada como referencia. El contador conserva su timestamp.
Esta convención es exclusiva de la simulación documentada, no de sensores reales.

## Features y artefactos

- `agregados.jsonl`: resultados minuto/hora/día por serie, con calidad y cobertura.
- `forecasting.jsonl`: objetivo de la hora indicada, hora local, día de semana,
  indicador de fin de semana, rezagos de 1 y 24 horas y media de las 24 horas
  anteriores. Ninguna feature utiliza la hora objetivo ni el futuro. `apto`
  exige cobertura completa del objetivo y disponibilidad completa de features.
- `anomalias.jsonl`: observado, calidad y cobertura, con los mismos antecedentes
  causales; disponible después del fin del intervalo. Conserva huecos y parciales
  para evaluar fallos de calidad, sin fabricar etiquetas de anomalía.
- `rechazos.jsonl`: índice de fila y motivo, sin incluir el contenido original.
- `manifest.json`: versión, configuración, hash de filas normalizadas, identidad
  y hash del archivo fuente H11, conteos y hashes/tamaños de las salidas.

Particiones temporales por posición horaria: aproximadamente 70% entrenamiento,
15% validación y 15% prueba. Las fronteras son comunes para todas las series
de la misma ventana; no hay mezcla aleatoria. Se trata de pronóstico de una
hora actualizado secuencialmente: cada predicción puede usar observaciones de
horas anteriores del mismo bloque de evaluación. No equivale a pronosticar
todo el bloque desde un único origen; ese experimento necesita otro protocolo.
No se ajustan escaladores, imputadores ni modelos usando validación o prueba.

## Pruebas

`python -m pytest tests/test_processing.py -q` verifica huecos, cobertura parcial,
separación de ámbitos/orígenes/sensores, conflictos, contadores y reinicios,
cambios de calibración, prorrateo, ausencia de información futura, particiones,
límites, reproducción byte a byte y transformación completa desde la muestra H11.

Ensayo local: nueve pruebas nuevas aprobadas; suite conjunta con 67 aprobadas,
26 omitidas por MySQL aislado no habilitado y dos avisos de deprecación. La
ejecución sobre la muestra H11 produjo 43950 agregados, 720 filas para forecasting
y 720 para anomalías. Las 12 lecturas no utilizables corresponden a fallos
sintéticos de sensor; se mantienen como huecos. Los artefactos de esa ejecución
se encuentran en `outputs/hito12`, excluidos de Git y regenerables con el comando.

El antiguo `build_analytic_dataset` se mantiene por compatibilidad con sus
consumidores; su resumen `coverage` es una fracción de filas válidas, no la
cobertura temporal de esta nueva API. Para nuevos experimentos utilizar
`build_pipeline`. Integrar estos artefactos en la ejecución periódica del backend
y evaluar precisión en campo son trabajos posteriores.
