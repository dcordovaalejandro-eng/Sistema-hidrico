# Analítica operativa: baseline v1

Implementa las ocho fases de la lista de tareas con modelos históricos explicables. No incorpora todavía modelos entrenados complejos ni probabilidades calibradas de avería. El módulo no ejecuta órdenes sobre actuadores.

## Estructura y persistencia

- `backend/app/models/analytics.py`: validación de consulta, umbrales y alertas con Pydantic.
- `backend/app/repositories/analytics.py`: consultas SQLAlchemy Core, historial y persistencia.
- `backend/app/services/analytics/features.py`: consumo horario a partir de totalizadores.
- `backend/app/services/analytics/engine.py`: features, patrones, forecasting y reglas.
- `backend/app/services/analytics/service.py`: autorización por membresía e instalación.
- `backend/app/api/analytics.py`: endpoints autenticados.
- `web/analytics.js` y `web/analytics.css`: panel conectado, sin valores predictivos ficticios.
- `database/migrations/005_analytics.sql`: tablas de ejecuciones y alertas predictivas.

Se reutilizan `mediciones`, `mensajes_iot`, `sensores` y `consumo_historico`: conservan timestamp UTC, instalación, punto, sensor, magnitud/unidad, origen, calidad y calibración. No se crean tablas ORM automáticamente. `analytics_ejecuciones.resultado_json` conserva patrones por intervalo, features, predicciones, evaluación y umbrales; `dataset_hash` identifica los datos utilizados. Las tablas antiguas `predicciones`/`patrones_consumo` siguen reservadas al diseño ML previo; este baseline usa ejecuciones versionadas para no cambiar sus contratos ni mezclar modelos.

## Preparación del dato

Solo se usan mensajes con reloj válido. Origen `real` y `simulado` siempre se consultan por separado. Nivel en cm, presión en kPa, caudal en L/min, consumo en L por hora, turbidez en NTU y pH adimensional. No convertir nivel a volumen sin geometría del depósito.

El consumo se obtiene de agregados completos de una hora con cobertura 100%. Si faltan, se derivan de deltas del totalizador: descartar reinicios, deltas negativos, calidad inválida, duplicados temporales y separaciones superiores a una hora. Prorratear intervalos que cruzan horas, aceptar solo horas con cobertura completa. Ante múltiples totalizadores en un punto, exigir agregados preparados para ese punto: no sumar sensores redundantes. Tampoco sumar puntos de entrada y salida de una misma instalación.

Las otras magnitudes se agrupan mediante promedio de las observaciones válidas por hora. Ese promedio no garantiza cobertura intrahoraria continua. Descartar la hora aún abierta y conservar el tramo horario continuo más reciente. Se exige un mínimo de 73 horas y dato reciente (máximo dos horas desde el inicio de la última hora completa). El backtest de 24 h exige al menos seis errores evaluables, por lo que requiere al menos 78 horas. Se recomienda reunir al menos una semana. El servicio limita consultas a 90 días y 100000 mediciones o agregados; ante exceso rechaza la consulta, sin truncar silenciosamente.

## Patrones y predicciones

El consumo esperado de la última hora completa compara la misma hora local de días anteriores, excluyendo el propio dato a evaluar y exigiendo tres antecedentes. Calcula consumo horario, media diaria sobre días de 24 horas completos, perfil por día de semana, pico, consumo nocturno (00–06 hora local), desviación absoluta/relativa, promedio móvil, desviación estándar y pendiente por hora.

Clasificación `normal`, `atipico`, `critico`: umbrales conjuntos de desviación relativa (25%/50%), dispersión (3/4 desviaciones estándar) y piso de 1 L. Las alertas de exceso de consumo requieren tres horas consecutivas anómalas; un único pico no basta. Posible fuga requiere además exceso nocturno y es una recomendación de inspección, no un diagnóstico.

Horizontes de 6, 12 y 24 h. Consumo utiliza promedio histórico por hora; otras magnitudes usan tendencia lineal de las últimas 24 horas. Backtest temporal al horizonte solicitado compara MAE con promedio horario y selecciona baseline si su MAE es menor. Reporta error relativo (nulo si todos los valores reales son cero), número de evaluaciones y fechas. Los límites crecen con horizonte/dispersión/error y respetan cero físico y rango pH 0–14.

Las bandas son heurísticas, sin cobertura estadística calibrada. Las probabilidades de alertas son niveles heurísticos explícitos (0.60 o 0.85), **no frecuencias de falla demostradas**. No mostrar 6.4% de falla ni otras cifras ficticias. Sin historia suficiente se responde `estado: "historial insuficiente"`, con listas vacías y detalle de series insuficientes; una instalación parcialmente cubierta responde `parcial`.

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
    "analytics": {"nivel_min_cm": 20, "presion_min_kpa": 50}
  }
}
```

Los números son ejemplos operativos, no límites universales. Opcionales: `ph_min`, `ph_max`, `turbidez_max_ntu`. Si falta un umbral, no emitir alertas de ese tipo. El servidor toma la última versión vigente al corte consultado. No constituye una evaluación de potabilidad. Para un sensor con historia suficiente, tres o más lecturas degradadas entre las últimas cinco generan aviso de revisión; una señal constante por sí sola no demuestra falla.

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

Los GET calculan sin escribir. `POST /runs` guarda una ejecución y sus alertas de forma atómica. Repetir el mismo cálculo no duplica resultados ni reactiva alertas resueltas. Nuevos datos pueden producir avisos nuevos: aún no se agrupan en incidentes continuos. No existe un scheduler automático; un operador o proceso autenticado debe ejecutar `/runs` periódicamente. Las alertas guardadas pueden quedar antiguas: revisar fechas y ejecutar de nuevo tras cambios importantes.

Ejemplo de alerta (campos adicionales de identidad y rango omitidos):

```json
{
  "tipo_alerta": "nivel_bajo",
  "severidad": "high",
  "probabilidad": 0.85,
  "probabilidad_metodo": "heuristica_no_calibrada",
  "ventana_horas": 24,
  "fecha_estimada": "2026-09-24T00:00:00Z",
  "mensaje": "Revisar abastecimiento: nivel bajo proyectado.",
  "estado": "activa"
}
```

El OpenAPI generado por la aplicación (`/openapi.json`) es la fuente del contrato implementado. `contracts/analytics.openapi.json` contiene las rutas analíticas; el contrato general anterior incluye también capacidades planificadas.

## Activación y web

1. Instalar `backend/requirements.txt` (incluye tzdata para zonas horarias en Windows).
2. Respaldar la base, detener escritores y ejecutar `database/Invoke-Migrations.ps1 -Mode upgrade ... -MaintenanceConfirmed`. La versión requerida pasa a 005, con 41 tablas. No se aplican migraciones al iniciar FastAPI.
3. Establecer `EXPECTED_SCHEMA_VERSION=005` en la configuración local.
4. Arrancar FastAPI y servir `web/` mediante HTTP local. Incluir el origen exacto de la web en `CORS_ORIGINS`.
5. En el dashboard introducir URL de API, instalación y access token emitido por el login existente. Consultar; después usar “Calcular y guardar alertas” para persistir.

El panel muestra riesgo futuro, consumo esperado por punto, probabilidad de falla no calibrada, recomendación, real vs esperado e historia + pronóstico con bandas. Los otros paneles siguen siendo demostrativos. HTTP para tokens solo se admite con localhost/127.0.0.1; usar HTTPS en otros destinos. El formulario con token es una integración técnica inicial, pendiente de una pantalla web de login completa.

## Diferencias de conceptos

- **Alerta en tiempo real:** una observación actual incumple una regla; no necesita pronóstico.
- **Alerta predictiva:** tendencia o patrón persistente sugiere riesgo en una ventana futura; informa incertidumbre, fecha y recomendación.
- **Patrón de consumo:** descripción histórica de demanda y su comparación con un intervalo observado; no equivale necesariamente a una alerta.

## Verificación y límites

Resultado local del 2026-09-23: **69 pruebas backend aprobadas, ninguna omitida**, sobre MySQL 8.0.43 temporal en puerto 33197, incluidas las suites de identidad y administración; dos advertencias de deprecación de Starlette/httpx preexistentes. Migraciones 001–005 verificadas en dos bases aisladas, con 41 tablas. `node web/tests/smoke.cjs` y `node web/tests/analytics.cjs` aprobados. Las pruebas web verifican lógica y renderizado de HTML/SVG; no constituyen inspección visual automatizada de navegador.

Pruebas del motor: baseline sin fuga de información del dato objetivo, anomalías persistentes, niveles descendentes, evaluación por horizonte, historia vacía/corta/antigua/con huecos, aislamiento de sensores, calidad, reinicios de contador, umbrales y validación de API. Pruebas MySQL: migración 005, persistencia idempotente, separación de origen, autorización entre organizaciones/roles y ciclo de estados de alertas. Pruebas web: renderizado de vistas, ausencia de predicciones de ejemplo en el panel y gráficos con datos de API.

No se ha validado rendimiento con grandes volúmenes ni exactitud predictiva con sensores de campo. La ingesta MQTT completa sigue siendo un hito separado. Los modelos más robustos, calibración probabilística, estacionalidad anual, alertas por incidentes y automatización de ejecuciones son evoluciones posteriores.
