# Hito 11 — Datos simulados trazables

Generador offline implementado en `backend/scripts/generate_simulation.py`.
Produce tres perfiles (hogar, universidad y comercio) con cinco escenarios cada
uno: normal, pico, consumo nocturno, posible fuga y fallo de sensor. Todos los
registros llevan `origen=simulado`; las identidades comienzan por `SIM-H11-`.
No abre conexiones ni inserta registros en bases de datos.

## Reproducir el dataset

Desde `backend`, usando el entorno Python del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/generate_simulation.py --output fixtures/hito11-repro --days 1 --step-seconds 3600
```

Ese comando reproduce la muestra versionada de `backend/fixtures/hito11`:
15 dispositivos independientes, 375 mensajes y 750 lecturas, incluyendo
un mensaje inicial de referencia por dispositivo. El directorio de destino
debe ser nuevo; el generador rechaza sobrescribir archivos existentes.

Para producir una semana a intervalos de 15 minutos:

```powershell
.\.venv\Scripts\python.exe scripts/generate_simulation.py --output fixtures/hito11-semana
```

Valores predeterminados: inicio `2026-09-21T05:00:00Z`, semilla `20260924`,
7 días y 900 segundos por intervalo. Se pueden indicar `--start`, `--seed`,
`--days` (1–31) y `--step-seconds` (60–3600, divisor de 86400). Se requiere
inicio UTC. No se usa la fecha del equipo. Misma versión, configuración y
semilla producen los mismos bytes en el entorno ensayado; para reproducir
experimentos, conservar también la versión de Python (3.12 en el proyecto).

## Archivos y trazabilidad

| Archivo | Contenido |
| --- | --- |
| `manifest.json` | Versión del generador, configuración, ID determinista del dataset, inventario simulado, unidades, supuestos y SHA-256/tamaño de los otros archivos. |
| `mensajes.jsonl` | Un sobre por línea compatible con `contracts/iot-v1.schema.json`; sin etiquetas extra ni credenciales. |
| `etiquetas.jsonl` | Referencia sintética por `uid + boot_id + secuencia`: perfil, escenario, evento efectivamente inyectado, intervalo y volumen esperado. |

Las etiquetas se mantienen fuera de los mensajes para no contaminar entradas
del detector o las variables predictoras. El ID del dataset identifica la
receta versionada; los hashes identifican los archivos concretos. Las unidades
son canónicas: `caudal_lmin` en L/min y `contador_l` en litros.

## Supuestos de los escenarios

Cada combinación de perfil y escenario tiene un dispositivo y punto ficticios
independientes. La misma semilla conserva el mismo ruido de base entre escenarios
del mismo perfil, facilitando comparaciones con el control normal.

- Hogar: demanda mayor entre 06–09 y 19–22; baja de madrugada.
- Universidad: actividad de lunes a viernes entre 08–19; demanda residual fuera
  del horario y en fines de semana.
- Comercio: actividad diaria entre 08–21.
- Pico: añade 10 L/min durante 12–13 del último día.
- Nocturno: añade 1.5 L/min durante 01–05 del último día.
- Posible fuga: añade 0.8 L/min durante todo el último día.
- Fallo de sensor: comunica `sin_dato`, valor nulo y código explícito entre
  10–12 del último día, tanto para caudal como para contador.

Horarios en Lima (UTC-05:00), evaluados en el centro del intervalo. El caudal
representa su media sintética, no una lectura instantánea. El timestamp es el
fin del intervalo. El contador parte de cero y suma `caudal × segundos / 60`.
Durante el fallo de comunicación con el sensor continúa la acumulación interna
simulada; el contador recuperado incluye ese volumen. El hueco no equivale a
consumo cero. No se simulan reinicios del contador (época constante 0).

## Alcance y límites

Las cifras y el ruido uniforme de ±10% son ilustrativos, no estimaciones de
consumo real ni un modelo hidráulico validado. No se generan presión, nivel,
potabilidad, fallos de red ni deriva del reloj. Una etiqueta `fuga_posible`
describe el incremento inyectado; no demuestra que un detector pueda diagnosticar
fugas de campo. No usar resultados sobre estos datos como métricas de precisión
productiva ni mezclarlos con mediciones reales.

El generador previo `generate_demo.py` conserva su propósito de alimentar el
panel web. Este dataset es independiente y no cambia sus fixtures ni interfaces.
La muestra corta sirve para contrato y reproducción; la semana permite evaluar
comportamientos temporales. El generador no ejecuta ni valida el detector.

Los sobres son entradas candidatas para probar el hito 10, no evidencia de
ingesta completada. Antes de enviarlos se necesita provisionamiento con origen
simulado, vinculación, sensores y calibraciones compatibles. El servicio de
ingesta actual requiere revisar la compatibilidad de la calibración compartida
de caudal/contador antes de ensayar estos sobres de dos magnitudes. No se envían
automáticamente a API, MQTT ni MySQL.

## Verificación

`python -m pytest tests/test_simulation.py -q` comprueba el contrato JSON Schema
de todos los sobres, origen, identidades únicas, correlación de etiquetas,
escenarios frente al control, conservación de volumen, recuperación del fallo,
reproducción byte a byte, hashes, configuración inválida y rechazo de sobrescritura.
La muestra versionada también se regenera y compara en las pruebas.

Resultado del ensayo local: 11 pruebas del hito 11 aprobadas; suite conjunta
con 58 aprobadas, 26 omitidas por MySQL aislado no habilitado y dos avisos de
deprecación de librerías. El generador y sus pruebas no requieren MySQL.
`.gitattributes` conserva LF en la muestra para preservar sus hashes al clonar
el repositorio en Windows.
