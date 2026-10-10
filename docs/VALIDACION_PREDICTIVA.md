# Validación predictiva offline — 9 de octubre de 2026

## Alcance

Backtest exploratorio reproducible sobre seis semanas de datos **sintéticos** del generador H11. No representa exactitud en campo, no autoriza desplegar el modelo y no cuenta para aceptación de CAP-13. Las series se separan por instalación, sensor y variable; ventanas cronológicas: 70% entrenamiento, 15% validación y 15% prueba sellada. Selección por MAE de validación entre persistencia, promedio de 24 h, regresión lineal regularizada y árbol CART poco profundo.

## Resultado agregado en prueba

| Variable | Horizonte | Series | Muestra prueba | MAE baseline | MAE elegido | RMSE baseline | RMSE elegido | Modelo ganador por validación |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `caudal_lmin` | 6 h | 15 | 2163 | 1.2790 | 0.3908 | 2.0383 | 0.9892 | `arbol_regresion` (15/15) |
| `caudal_lmin` | 12 h | 15 | 2091 | 1.2270 | 0.4222 | 1.6601 | 1.0972 | `arbol_regresion` (15/15) |
| `caudal_lmin` | 24 h | 15 | 1914 | 0.6211 | 0.3161 | 1.5159 | 0.8974 | `arbol_regresion` (10/15) |
| `consumo_l` | 6 h | 15 | 2160 | 76.6657 | 23.4612 | 122.1897 | 59.3919 | `arbol_regresion` (15/15) |
| `consumo_l` | 12 h | 15 | 2088 | 73.6077 | 25.3542 | 99.5922 | 65.8786 | `arbol_regresion` (15/15) |
| `consumo_l` | 24 h | 15 | 1911 | 37.3188 | 18.9534 | 91.0227 | 53.8617 | `arbol_regresion` (10/15) |

Las 90 combinaciones serie/horizonte fueron evaluables. El arbol gano por MAE de validacion en 80/90 combinaciones; la prueba sellada mostro menor MAE y RMSE agregados que el baseline en este simulador. Las MAE se ponderan por objetivos; RMSE se agrupa como raiz del error cuadratico medio conjunto. Cada pronostico usa los 24 bloques completos anteriores al inicio del horizonte; ningun dato del bloque objetivo o de una lectura recibida despues del origen se admite como feature. El resultado sigue condicionado a reglas y patrones del simulador y puede reflejar fidelidad al generador; no debe interpretarse como mejora esperada sobre consumo real. Los resultados individuales y cortes temporales estan en el JSON reproducible abajo. No se promueve ni se calibra el modelo de produccion con estos datos.

## Reproducción y trazabilidad

```powershell
cd backend
.\.venv\Scripts\python.exe scripts/generate_simulation.py --output outputs/backtest-sim6weeks-hourly-20261009 --days 42 --step-seconds 3600 --seed 20261009
.\.venv\Scripts\python.exe scripts/build_analytics_dataset.py --source outputs/backtest-sim6weeks-hourly-20261009 --output outputs/backtest-sim6weeks-hourly-20261009-processed-asof-v3 --granularidad hora --granularidad dia
.\.venv\Scripts\python.exe scripts/evaluate_forecast.py --source outputs/backtest-sim6weeks-hourly-20261009-processed-asof-v3 --output outputs/backtest-sim6weeks-hourly-20261009-evaluation-v3.json
```

- Dataset ID: `7a97b47137ec8649e817dda2fff70b254008fd80352b06cabfd77c1076b7b889`.
- Hash normalizado del pipeline: `f260065988c01b0b083be2c97d6797fb14c9011cfd954673ed2f8df3b3a5c854`.
- ID de evaluacion v3: `f67c0bc407ec8e442c8b7b1a44652f6ad2aad201a37539c05bd741522ef378cc`.
- SHA-256 del JSON de evaluacion: `027c3a3c2c734ecaa3ad181df8cebebc14eff670baea9ba85fc02bceb89947a88`.
- Los JSONL/JSON están bajo `backend/outputs/` (excluidos de Git); los manifiestos contienen hashes de archivos y parámetros.
- Agregados: hora y día; 30.255 filas de entrada, 12 rechazos por problemas sintéticos de calidad/formato; 30 series, 30.240 agregados horarios, 30.240 objetivos de forecasting, 30.240 filas de anomalías y 1.260 agregados diarios.

## Qué falta para validar científicamente

Protocolo de promoción preregistrado para el filtro online de tendencia frente al promedio horario: MAE como métrica primaria; mínimo 24 orígenes evaluados; reducción relativa de MAE de al menos 10%; sesgo medio absoluto normalizado por la media de |observado| no mayor a 10%. Si falla cualquier condición, se conserva el baseline. Estas ventanas pueden solaparse y no son 24 observaciones independientes; el filtro sólo evita promociones débiles, no acredita calidad científica ni rendimiento de campo. Antes de promover un modelo con bandas calibradas se exige además cobertura y amplitud por horizonte en validación temporal purgada, revisión de eventos y prueba real sellada; ningún criterio basado en H11 sintético cuenta como evidencia real. Seis semanas reales son requisito de partida, no garantía de suficiencia. En Android la severidad se deriva de reglas heurísticas y la probabilidad se muestra como no disponible; esta evaluación offline no se integra en las predicciones en línea.

## Intervalos predictivos (evaluacion v3)

El evaluador version 3 alinea cada origen con el inicio del bloque horario y
usa solo las 24 horas completas previas disponibles en ese instante. Los radios conformales
simetricos se calculan con errores absolutos de validacion temporal (predictores ajustados
solo en entrenamiento) y la cobertura/ancho se miden en el bloque de prueba sellado.
El bloque de prueba no elige el modelo ni el radio. Resumen ponderado por numero
de objetivos de prueba, usando el modelo ganador por MAE de validacion:

| Variable | Horizonte | N prueba | Cobertura banda nominal 80 % | Ancho medio | Cobertura banda nominal 95 % | Ancho medio |
|---|---:|---:|---:|---:|---:|---:|
| caudal_lmin | 6 h | 2163 | 80.54 % | 1.8567 | 93.67 % | 3.6362 |
| caudal_lmin | 12 h | 2091 | 79.48 % | 1.9050 | 93.30 % | 3.5462 |
| caudal_lmin | 24 h | 1914 | 77.48 % | 0.8063 | 95.45 % | 3.0649 |
| consumo_l | 6 h | 2160 | 80.51 % | 111.4034 | 93.66 % | 218.1744 |
| consumo_l | 12 h | 2088 | 79.45 % | 114.2987 | 93.30 % | 212.7745 |
| consumo_l | 24 h | 1911 | 77.76 % | 48.4612 | 95.19 % | 183.8878 |

Los anchos estan en la unidad de la variable correspondiente. En este escenario
sintetico, la cobertura de 95 % quedo entre 93.30 % y 95.45 % y las bandas 80 %
quedaron bajo nominal en cuatro de seis grupos. Es evidencia de descalibracion,
no una garantia probabilistica. La autocorrelacion, deriva y distribucion del
generador limitan cualquier interpretacion conformal; ademas se reportan
resultados agregados y el artefacto conserva los resultados por serie. Este
procedimiento habilita evaluacion honesta, no cambia las bandas heuristicas del
forecast en linea ni habilita riesgo probabilistico.

## Disponibilidad de datos y fuentes físicas

El pipeline v1 conserva `available_at` por lectura; para una extracción física se
usa `mensajes_iot.recibido_en` como hora de disponibilidad y se congela un corte de
recepción en el manifiesto. Las variables de entrada de cada origen se reconstruyen
con lecturas recibidas hasta ese instante. El evaluador exige que cada etiqueta de
entrenamiento y validación estuviera disponible antes del corte correspondiente;
las etiquetas de prueba se usan únicamente para medir retrospectivamente el bloque
sellado. Esto evita que una lectura tardía parezca conocida antes de llegar.

`backend/scripts/build_real_analytics_dataset.py` implementa la extracción de una
organización e instalación, con sensor opcional, transacción PostgreSQL de solo
lectura, referencia de autorización hasheada, calidad y referencia de calibración.
La integración automatizada se ejecutó contra un fixture sintético en PGlite; no
hay aún una fuente física autorizada. Por ello, las métricas de este documento
siguen siendo exclusivamente sintéticas y no son evidencia de precisión de campo.

## Evaluacion de alertas por eventos (2026-10-10)

`backend/scripts/evaluate_incidents.py` calcula desempeño de alertas futuras a nivel de evento, no de lectura correlacionada. Compara `clase` e `instalacion_id`, empareja cada alerta como maximo con un evento confirmado independiente, exige que la alerta ocurra antes del inicio y limita anticipacion a 24 horas por defecto. Reporta precision, recall, F1, falsas alertas por instalacion-dia, mediana de anticipacion, conteos y bandas de Wilson 95% para precision/recall. Las bandas binarias suponen eventos independientes y pueden ser optimistas con agrupamiento por instalacion; la salida lo advierte. Cada archivo JSONL se lee una sola vez como snapshot UTF-8; su SHA-256 y byte count en el manifiesto corresponden exactamente a las filas evaluadas. El CLI rechaza reutilizar un mismo archivo como dos fuentes y evita que `--output` sobrescriba un insumo.

La cobertura se divide por intervalos continuos. Para recall, un evento sin las `max_lead_hours` previas queda como censurado por borde izquierdo y no se cuenta como FN; una alerta que coincida con ese evento queda visible en `matches_to_left_censored_events`, no se cuenta como falso positivo. Para precision/tasa de falsas alertas, una alerta no emparejada sin el horizonte completo posterior se excluye por censura derecha. El emparejamiento exige que alerta y evento pertenezcan al mismo intervalo continuo; nunca cruza huecos de observación. El denominador de falsas alertas usa días de instalación con seguimiento completo de ese horizonte. El reporte conserva conteos de censura para que no se oculten exclusiones.

Entradas JSONL requeridas, todas con `origen` identico:

- eventos confirmados e independientemente adjudicados: `event_id`, `instalacion_id`, `clase`, `inicio_utc`, `origen`;
- todas las alertas predictivas emitidas en la ventana: `alerta_id`, `instalacion_id`, `clase`, `emitida_en_utc`, `origen`;
- cobertura observada y adjudicada por instalacion: `instalacion_id`, `desde_utc`, `hasta_utc`, `origen`.

Ejemplo reproducible una vez que existan esos archivos:

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_incidents.py --events outputs/field/events.jsonl --alerts outputs/field/alerts.jsonl --coverage outputs/field/coverage.jsonl --source real --max-lead-hours 24 --output outputs/field/event-metrics.json
```

El conjunto de eventos debe formarse sin mirar las alertas: incluye todos los eventos detectados por inspeccion/operacion, no solo los que la plataforma notifico. El archivo de alertas debe incluir todos los avisos del mismo periodo, y cobertura debe incluir solo intervalos cuya observacion sea defendible. La herramienta rechaza mezcla real/simulado, fechas sin zona, coberturas solapadas, IDs repetidos y eventos/alertas fuera de cobertura. Sin ledger independiente completo, recall y falsas alertas no son estimables de manera valida; las cinco etiquetas feedback de una alerta por si solas no corrigen esa falta. Tampoco calcula Brier, calibracion probabilistica ni demuestra el objetivo 90%. Las pruebas son fixtures artificiales para verificar aritmetica, no datos o resultados de campo.

La CLI deja además un manifiesto reproducible sin copiar rutas locales: SHA-256, bytes y filas de cada uno de los tres JSONL, junto con `event_evaluation_v1`, procedencia y configuración del emparejamiento. Prueba de CLI comprueba el manifiesto y la carga del artefacto JSON.
