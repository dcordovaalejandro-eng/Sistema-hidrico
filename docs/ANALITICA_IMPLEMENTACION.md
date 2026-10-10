# Analítica operativa: baseline v1

Implementa las ocho fases de la lista de tareas con modelos históricos explicables. No incorpora todavía modelos entrenados complejos ni probabilidades calibradas de avería. El módulo no ejecuta órdenes sobre actuadores.

## Estructura y persistencia

- `backend/app/models/analytics.py`: validación de consulta, umbrales y alertas con Pydantic.
- `backend/app/repositories/analytics.py`: consultas SQLAlchemy Core, historial y persistencia.
- `backend/app/services/analytics/features.py`: consumo horario a partir de totalizadores.
- `backend/app/services/analytics/engine.py`: features, patrones, forecasting y reglas.
- `backend/app/services/analytics/service.py`: autorización por membresía e instalación.
- `backend/app/api/analytics.py`: endpoints autenticados.
- `web/dashboard-session.js`: sesión, selección de instalación y configuración administrativa integrada.
- `database/migrations/005_analytics.sql`: tablas de ejecuciones y alertas predictivas.

Se reutilizan `mediciones`, `mensajes_iot`, `sensores` y `consumo_historico`: conservan timestamp UTC, instalación, punto, sensor, magnitud/unidad, origen, calidad y calibración. No se crean tablas ORM automáticamente. `analytics_ejecuciones.resultado_json` conserva patrones por intervalo, features, predicciones, evaluación y umbrales; `dataset_hash` identifica los datos utilizados. Las tablas antiguas `predicciones`/`patrones_consumo` siguen reservadas al diseño ML previo; este baseline usa ejecuciones versionadas para no cambiar sus contratos ni mezclar modelos.

## Preparación del dato

Solo se usan mensajes con reloj válido. Origen `real` y `simulado` siempre se consultan por separado. Nivel en cm, presión en kPa, caudal en L/min, consumo en L por hora, turbidez en NTU y pH adimensional. No convertir nivel a volumen sin geometría del depósito.

El consumo se obtiene de agregados completos de una hora con cobertura 100%. Si faltan, se derivan de deltas del totalizador: descartar reinicios, deltas negativos, calidad inválida, duplicados temporales y separaciones superiores a una hora. Prorratear intervalos que cruzan horas, aceptar solo horas con cobertura completa. Ante múltiples totalizadores en un punto, exigir agregados preparados para ese punto: no sumar sensores redundantes. Tampoco sumar puntos de entrada y salida de una misma instalación.

Las otras magnitudes se agrupan mediante promedio de las observaciones válidas por hora. Ese promedio no garantiza cobertura intrahoraria continua. Descartar la hora aún abierta y conservar el tramo horario continuo más reciente. Se exige un mínimo de 73 horas y dato reciente (máximo dos horas desde el inicio de la última hora completa). El backtest de 24 h exige al menos seis errores evaluables, por lo que requiere al menos 78 horas. Se recomienda reunir al menos una semana. El servicio limita consultas a 90 días y 100000 mediciones o agregados; ante exceso rechaza la consulta, sin truncar silenciosamente.

## Patrones y predicciones

El consumo esperado de la última hora completa compara la misma hora local de días anteriores, excluyendo el propio dato a evaluar y exigiendo tres antecedentes. Calcula consumo horario, media diaria sobre días de 24 horas completos, perfil por día de semana, pico, consumo nocturno (00–06 hora local), desviación absoluta/relativa, promedio móvil, desviación estándar y pendiente por hora.

Clasificación `normal`, `atipico`, `critico`: umbrales conjuntos de desviación relativa (25%/50%), dispersión (3/4 desviaciones estándar) y piso de 1 L. Las alertas de exceso de consumo requieren tres horas consecutivas anómalas; un único pico no basta. Posible fuga requiere además exceso nocturno y es una recomendación de inspección, no un diagnóstico.

## Hito 15: anomalías observadas

El motor devuelve `anomalias` por separado de `alertas` predictivas. Cada evento incluye punto, sensor, origen, inicio, fin, duración y evidencia (con identificador de regla). En consumo, tres horas completas consecutivas deben exceder su propio promedio histórico más el umbral de desviación; las tres horas deben estar entre 00:00 y 06:00 locales para añadir `consumo_nocturno`. Un pico aislado no crea evento. La evidencia conserva real, esperado, umbral y categoría de cada hora. El texto habla de una **posible** fuga que requiere inspección, nunca de una fuga confirmada.

`flujo_continuo` usa lecturas válidas de `caudal_lmin`, no volúmenes horarios: un volumen positivo en una hora no demuestra flujo continuo. Solo se evalúa si la configuración versionada de la instalación define `analytics.flujo_min_lmin` (> 0). Puede ajustar `flujo_duracion_min` (30 por defecto) y `flujo_max_intervalo_s` (120 por defecto) según la cadencia real del sensor. Exige al menos tres muestras, tiempo cubierto suficiente, huecos no superiores al máximo y última lectura reciente. Lecturas inválidas, valores bajo umbral y huecos cortan el episodio. La evidencia incluye umbral, número de muestras, mínimo y promedio observados; no extrapola entre huecos.

`GET /api/v1/analytics/patterns` incluye `anomalias` junto a los patrones, y `POST /runs` las conserva en el resultado versionado de la ejecución. El dashboard conectado las muestra como observaciones, separadas de los riesgos proyectados. La persistencia operativa y notificación web se implementan aparte en el hito 17.

Horizontes de 6, 12 y 24 h. Consumo utiliza promedio histórico por hora; otras magnitudes usan tendencia lineal de las últimas 24 horas. Backtest temporal al horizonte solicitado compara MAE con promedio horario y selecciona baseline si su MAE es menor. Reporta error relativo (nulo si todos los valores reales son cero), número de evaluaciones y fechas. Los límites crecen con horizonte/dispersión/error y respetan cero físico y rango pH 0–14.

Las bandas son heurísticas, sin cobertura estadística calibrada. El motor no publica probabilidades de alerta mientras no exista calibración con eventos revisados: `probabilidad` es `null` y `probabilidad_metodo` indica que no está disponible. Los niveles de severidad son reglas operativas, no probabilidades ni frecuencias de falla. Sin historia suficiente se responde `estado: "historial insuficiente"`, con listas vacías y detalle de series insuficientes; una instalación parcialmente cubierta responde `parcial`.

## Hito 16: comparación temporal de forecasting

La evaluación offline usa `agregados.jsonl` y su `manifest.json` generados por `backend/scripts/build_analytics_dataset.py`. Comprueba el SHA-256 antes de calcular y emite un JSON nuevo (no sobrescribe resultados anteriores):

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\evaluate_forecast.py --source C:\ruta\dataset-procesado --output C:\ruta\evaluacion.json
```

Para cada instalación, origen, punto, sensor y variable compara persistencia, promedio de 24 h, regresión lineal regularizada y árbol de regresión de profundidad 2. Usa solo horas completas: huecos o calidad parcial se excluyen, no se interpolan. Las variables son última lectura, media y cambio en 24 h y hora UTC del objetivo codificada como seno/coseno. Se forman ejemplos desde la hora de origen hasta objetivos a 6, 12 y 24 h; ninguna variable usa información posterior al origen.

La separación cronológica es 70% entrenamiento, 15% validación y 15% prueba por serie. Los ejemplos cuyo objetivo cruza un corte se purgan; así las etiquetas de entrenamiento ya existen al iniciar validación. Se elige por MAE de validación, favoreciendo la línea base en empates. Luego se reajusta con etiquetas disponibles antes de prueba y se reportan MAE, RMSE y tamaños de muestra en el bloque de prueba. No se selecciona con prueba. Si un bloque tiene menos de ocho ejemplos, la serie figura como `historial insuficiente`. Se agregan MAE ponderados por número de ejemplos por instalación, variable y horizonte, sin mezclar unidades de magnitudes distintas.

El resultado registra versión del evaluador, versión/hash/ID del dataset fuente, variables, modelos, cortes, selección y `resultado_id`. Una ventaja observada en datos simulados no demuestra mejora en campo. El endpoint y panel actuales siguen usando el baseline horario: no se despliega automáticamente el ganador offline, ni se afirma precisión validada con sensores reales.

## Hito 17: incidentes y notificaciones dentro de la web

`POST /api/v1/analytics/runs` persiste incidentes operativos en las tablas ya existentes `alertas` y `notificaciones`. Usa anomalías observadas de consumo alto, flujo continuo y exceso nocturno, más riesgos predictivos de consumo, fuga posible y nivel bajo. Distingue en la evidencia si la fuente fue observada o proyectada. La posible fuga nunca se presenta como diagnóstico confirmado. La prioridad es preventiva por defecto y crítica para riesgo fuerte de nivel bajo o desconexión prolongada. Se asigna una notificación web a cada miembro activo de la organización; `GET /notifications` devuelve solo las de la persona autenticada, en su instalación y origen autorizados.

La pérdida de comunicación se calcula únicamente con la última comunicación registrada de un dispositivo ya activo y `desconexion_s` de una configuración vigente. Solo se evalúa para consultas próximas al instante actual (±5 minutos), ya que el inventario conserva el último contacto, no una serie histórica de conectividad. Sin configuración, última señal o dispositivo activo no se afirma desconexión. Se conserva la evidencia del último contacto y del retraso. No hay sondeo autónomo: se requiere ejecutar `/runs` periódicamente para generar nuevos incidentes. No se envía correo, push ni WhatsApp.

La clave de deduplicación incluye instalación, origen, tipo, objetivo y día UTC. Repetir el cálculo en el mismo día no crea copias ni reinicia incidentes cerrados; un día nuevo puede abrir un recordatorio por condición persistente. La atención permite `abierta` → `reconocida` → `resuelta`/`descartada`, o cierre directo desde `abierta`; una alerta cerrada no se reabre. Cada cambio efectivo se registra en auditoría. Solo administrador u operador cambia estados; lector/analista puede consultar. La web muestra incidentes y número de notificaciones activas, sin mezclarlos con los riesgos predictivos guardados.

Rutas adicionales autenticadas: `GET /api/v1/analytics/incidents`, `GET /api/v1/analytics/incidents/{id}`, `GET /api/v1/analytics/incidents/{id}/history`, `PATCH /api/v1/analytics/incidents/{id}` con `{"estado":"reconocida"|"resuelta"|"descartada"}`, y `GET /api/v1/analytics/notifications`. El historial lista actor, acción y fecha auditada. La implementación usa el esquema 005 ya existente; aún requiere validación de integración contra MySQL y revisión en campo antes de operación productiva.

## Configurar límites operativos

Usar la ruta administrativa existente `POST /api/v1/organizaciones/{org}/instalaciones/{id}/configuraciones`, con `parametros.analytics`:

```json
{
  "vigente_desde": "2026-09-23T00:00:00.000Z",
  "parametros": {
    "schema_version": 1,
    "cadencia_s": 60,
    "desconexion_s": 180,
    "reglas": [],
    "analytics": {"nivel_min_cm": 20, "presion_min_kpa": 50,
                  "flujo_min_lmin": 0.5, "flujo_duracion_min": 30,
                  "flujo_max_intervalo_s": 120}
  }
}
```

Los números son ejemplos operativos, no límites universales. Opcionales: `ph_min`, `ph_max`, `turbidez_max_ntu` y `flujo_min_lmin`. Si falta un umbral, no emitir eventos de ese tipo. El servidor toma la última versión vigente al corte consultado. No constituye una evaluación de potabilidad. Para un sensor con historia suficiente, tres o más lecturas degradadas entre las últimas cinco generan aviso de revisión; una señal constante por sí sola no demuestra falla.

## API

Todas las rutas requieren `Authorization: Bearer <access_token>` y membresía vigente en la organización de la instalación. Lectores/analistas pueden consultar; administradores/operadores pueden guardar ejecuciones y cambiar estados. El token no se guarda en localStorage.

```http
GET /api/v1/analytics/patterns?instalacion_id=1&origen=real
GET /api/v1/analytics/predictions?instalacion_id=1&variable=nivel_cm&horizonte=24
POST /api/v1/analytics/runs?instalacion_id=1&horizonte=24
GET /api/v1/analytics/alerts?instalacion_id=1&estado=activa&severidad=high
GET /api/v1/analytics/alerts/{id}?instalacion_id=1
PATCH /api/v1/analytics/alerts/{id}?instalacion_id=1
Content-Type: application/json

{"estado":"resuelta"}
```

Estados: `activa`, `resuelta`, `ignorada`. Severidad: `low`, `medium`, `high`, `critical`. El baseline emite medium/high/critical según evidencia y horizonte; low queda admitido en el contrato.

Filtros: `instalacion_id`, `desde`, `hasta` (timestamps con zona), `origen`, `variable`, `horizonte`, `severidad`, `tipo_alerta`, `estado`, `limite` (1–500) y `offset`. Por defecto: últimos 14 días, origen real, horizonte 24 h. Para alertas, el rango filtra **fecha estimada** entre `desde` y `hasta + horizonte`, de forma que incluya riesgos futuros. El detalle por ID ignora filtros de lista y conserva instalación/origen.

Los GET calculan sin escribir. `POST /runs` guarda una ejecución, alertas predictivas, incidentes operativos y notificaciones web de forma atómica. Repetir el mismo cálculo no duplica resultados ni reactiva alertas cerradas. Nuevos datos pueden producir avisos nuevos; los incidentes se agrupan por objetivo y día UTC, no por episodios continuos de duración arbitraria. No existe un scheduler automático; un operador o proceso autenticado debe ejecutar `/runs` periódicamente. Las alertas guardadas pueden quedar antiguas: revisar fechas y ejecutar de nuevo tras cambios importantes.

Ejemplo de alerta (campos adicionales de identidad y rango omitidos):

```json
{
  "tipo_alerta": "nivel_bajo",
  "severidad": "high",
  "probabilidad": null,
  "probabilidad_metodo": "no_disponible_sin_calibracion",
  "ventana_horas": 24,
  "fecha_estimada": "2026-09-24T00:00:00Z",
  "mensaje": "Revisar abastecimiento: nivel bajo proyectado.",
  "estado": "activa"
}
```

El OpenAPI generado por la aplicación (`/openapi.json`) es la fuente del contrato implementado. `contracts/analytics.openapi.json` contiene las rutas analíticas; el contrato general anterior incluye también capacidades planificadas.

## Activación y web

1. Instalar `backend/requirements.txt` (incluye tzdata para zonas horarias en Windows).
2. Para PostgreSQL/Supabase nuevo, instalar `database/supabase/001_schema.sql` (versión 009. Para una base existente en 007, aplicar `003_monitoreo_sensores.sql`; para una ya en 008, aplicar `004_feedback_alertas.sql` para recopilar etiquetas de evento sin alterar alertas. Para una base existente en 006, ensayar y aplicar `database/supabase/002_alertas_sin_probabilidad_heuristica.sql` con una cuenta propietaria; limpia los valores de probabilidad heuristica y conserva alertas/evidencia. Las migraciones 001-008 bajo `database/migrations` son MySQL histórico y no se ejecutan en PostgreSQL.
3. Establecer `EXPECTED_SCHEMA_VERSION=009` en la configuración local.
4. Arrancar FastAPI y servir `web/` mediante HTTP local. Incluir el origen exacto de la web en `CORS_ORIGINS`.
5. Iniciar sesión en el dashboard, elegir organización e instalación y consultar. Para generar incidentes periódicamente, ejecutar `backend/scripts/run_analytics.py --interval-seconds 300` como proceso supervisado separado de FastAPI.

El dashboard muestra consumo, pronóstico, alertas predictivas e incidentes para el origen real. Cuando falta historia, presenta estado vacío y no inventa mediciones. La API devuelve `probabilidad: null` hasta disponer de calibración; web y Android indican que esa probabilidad no está disponible. Las bandas siguen siendo orientativas y no calibradas.

## Diferencias de conceptos

- **Alerta en tiempo real:** una observación actual incumple una regla; no necesita pronóstico.
- **Alerta predictiva:** tendencia o patrón persistente sugiere riesgo en una ventana futura; informa incertidumbre, fecha y recomendación.
- **Patrón de consumo:** descripción histórica de demanda y su comparación con un intervalo observado; no equivale necesariamente a una alerta.

## Verificación y límites

Resultado local del 2026-09-23: **69 pruebas backend aprobadas, ninguna omitida**, sobre MySQL 8.0.43 temporal en puerto 33197, incluidas las suites de identidad y administración; dos advertencias de deprecación de Starlette/httpx preexistentes. Migraciones 001–005 verificadas en dos bases aisladas, con 41 tablas. `node web/tests/smoke.cjs` y `node web/tests/analytics.cjs` aprobados. Las pruebas web verifican lógica y renderizado de HTML/SVG; no constituyen inspección visual automatizada de navegador.

Pruebas del motor: baseline sin fuga de información del dato objetivo, anomalías persistentes, niveles descendentes, evaluación por horizonte, historia vacía/corta/antigua/con huecos, aislamiento de sensores, calidad, reinicios de contador, umbrales y validación de API. Pruebas MySQL: migración 005, persistencia idempotente, separación de origen, autorización entre organizaciones/roles y ciclo de estados de alertas. Pruebas web: renderizado de vistas, ausencia de predicciones de ejemplo en el panel y gráficos con datos de API.

No se ha validado rendimiento con grandes volúmenes ni exactitud predictiva con sensores de campo. La ingesta MQTT completa sigue siendo un hito separado. Los modelos más robustos, calibración probabilística, estacionalidad anual, alertas por incidentes y automatización de ejecuciones son evoluciones posteriores.

## Disponibilidad temporal online — 10 de octubre de 2026

La consulta analítica ahora conserva `available_at` y filtra mensajes por `recibido_en <= hasta`, y agregados por `actualizado_en <= hasta`. Los consumos derivados propagan la máxima disponibilidad de sus lecturas contribuyentes. El motor descarta filas posteriores al corte y, en cada origen de backtest, admite solamente horas cuyos contribuyentes estaban disponibles; conserva un sufijo continuo de al menos 48 horas y exige la última hora del origen. Una carga masiva tardía no puede generar una validación retrospectiva ficticia. No se interpolan los huecos ni se reconstruyen parcialmente buckets tardíos.

Verificación: 53 pruebas aprobadas de availability, calibración, analytics, processing y scheduled; además 1 prueba de integración PGlite aprobada con ingesta HTTP y consulta antes/después de la recepción. Dos advertencias de deprecación en ambas ejecuciones. Configuración de prueba: EXPECTED_SCHEMA_VERSION=009, TEMP/TMP en D:, HIDRICO_TEST_PGLITE=1 únicamente para integración. No se usó producción.

Límites: los agregados mutables sólo conservan su versión actual; el filtro por actualizado_en es conservador y no recupera versiones históricas. Los adaptadores históricos sin available_at mantienen compatibilidad usando cierre de hora como disponibilidad supuesta; no deben emplearse como evidencia as-of real. La prueba de integración verifica lecturas; falta extender evidencia de integración a actualización de agregados y al worker completo. No se recalcularon ejecuciones persistidas. Pendientes siguientes: revisar esos casos de integración y después las transiciones de persistencia/ACK del firmware. No se acepta CAP-13 ni el piloto con estas pruebas.

## Integración de disponibilidad de agregados — 10 de octubre de 2026

Se amplió `test_postgresql_wire.py` con un ensayo real de SQL en PGlite: 150 agregados con disponibilidad de cierre explícita producen pronósticos mediante `process_installation`; repetir el mismo corte conserva una única ejecución persistida. Un UPDATE de volumen ejecuta el trigger `tr_consumo_actualizado`; el corte anterior excluye la versión nueva y el corte posterior la incluye junto con su fecha de actualización. No se inventa la versión antigua eliminada. También se repitió el ensayo de ingesta con recepción tardía.

Resultado: **2 aprobadas, 10 deseleccionadas, 2 advertencias de deprecación**. Comando: `python -m pytest backend/tests/test_postgresql_wire.py -k 'aggregate_revisions or analytics_excludes_reading' -q -p no:cacheprovider`, con EXPECTED_SCHEMA_VERSION=009, HIDRICO_TEST_PGLITE=1 y TEMP/TMP en D:. La prueba nativa existente ahora declara explícitamente que su fixture histórico estuvo disponible al cierre de cada hora; antes insertaba con hora actual y ya no representaba un historial oportuno bajo la consulta corregida. Esa prueba nativa no se ejecutó en este incremento.

Alcance: consulta SQL, trigger, cálculo por instalación, persistencia e idempotencia en entorno aislado; no verifica exclusión mutua entre procesos del `run_once`, ni instalación física. CAP-12/13/14 siguen parciales; no cambia el denominador ni la aceptación del piloto. Siguiente trabajo: corregir y probar estado de cola, identidad de ACK y recuperación del firmware, conservando el diagnóstico de riesgos hasta disponer de evidencia.
