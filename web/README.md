# Yaku Insight — interfaz web

La página pública está en [index.html](index.html). El [portal de cuenta y administración](portal.html)
se sirve junto con FastAPI en `/web/portal.html`. Ver [configuración, flujos y pruebas](../docs/13_PAGINA_WEB.md).

Primera versión visual basada en el mockup de referencia: navegación lateral, cinco indicadores, reservorio ilustrado, estado de tubería y ESP32, sensores, gráficos, calidad del agua, alertas y esquema de distribución. Diseño adaptable a escritorio, tablet y móvil.

La interfaz aplica la guía visual de Yaku Insight: azul profundo `#0B3D91`, turquesa `#00B4E6`, rosa amazónico `#F4A7B9`, verde selva `#4F8A58` y blanco niebla `#F7F7F7`. Usa Montserrat en títulos y marca e Inter en texto de lectura. Los iconos mantienen trazo redondeado. El símbolo en `assets/yaku-mark-derived.png` se extrajo de la imagen enviada en el chat; es un recurso derivado de presentación. Reemplazarlo por el PNG/SVG maestro de la marca cuando esté disponible para garantizar fidelidad perfecta.

## Abrir

Servir la carpeta por HTTP desde la raíz del proyecto (la demo carga un JSON local mediante `fetch`; abrir `index.html` como `file://` no basta):

```powershell
python -m http.server 8080 --directory web --bind 127.0.0.1
```

Visitar `http://127.0.0.1:8080`. No requiere instalación de dependencias ni compilación. Las fuentes de Google son opcionales; sin internet se utiliza Arial.

## Cloudflare Pages

Para desplegar este sitio en Cloudflare Pages:

1. Crea un proyecto nuevo en Cloudflare Pages.
2. Conecta el repositorio y selecciona la carpeta raíz del proyecto o, si el repositorio tiene varias carpetas, usa la carpeta `web` como raíz de despliegue.
3. Si la raíz es el repositorio, usa `web` como output directory y deja vacío el build command.
4. El dominio raíz debe apuntar a `index.html` (landing/login).
5. El dashboard se sirve en `/dashboard` y el portal de cuenta en `/portal`.

Cloudflare Pages publica archivos estáticos. El login y la administración necesitan que `/api/v1`
esté conectado a FastAPI en el mismo origen. Sin esa conexión, el landing muestra un aviso al
intentar iniciar sesión. El formulario de contacto prepara un mensaje copiable; aún no lo envía.

Las reglas de redirección ya están en `web/_redirects`:

```text
/login /index.html 301
/login.html /index.html 301
```

Cloudflare Pages resuelve automáticamente `/portal` desde `portal.html` y `/dashboard` desde
`dashboard.html`; no deben añadirse redirecciones en sentido inverso.

## Funcionalidad

- Nueve vistas: resumen, patrones, predicción, riesgo futuro, alertas predictivas, historial/métricas, reservorios demo, sensores demo y configuración.
- El panel abre con un escenario sintético fijo y rotulado; funciona sin backend ni credenciales. El escenario no refleja sensores reales. La conexión autenticada reemplaza la demo.
- Conexión por API, instalación y token en memoria; desconexión borra resultados y credenciales locales de sesión.
- Filtros de origen, historia, horizonte 6/12/24 h, variable y rango de fechas.
- Alertas persistidas con filtros de severidad/tipo/estado, paginación, detalle, resolución, ignorado y reactivación.
- Resultados y filtros conservados al navegar. Respuestas tardías de consultas anteriores no sustituyen la instalación actual.
- Comparación real/esperado, consumo diario/nocturno/pico, curvas de pronóstico e indicadores de calidad por serie.
- Búsqueda de sensores por nombre, modelo o identificador.
- Selección de periodos en los gráficos de ejemplo.
- Filtro de alertas y diálogo de detalle accesible con Escape.
- Nombre de instalación y vista compacta persistidos en `localStorage`.
- Menú móvil, foco visible y soporte de movimiento reducido.

## Alcance

Los indicadores originales, estados de conexión, alertas y series de demostración son simulados. La demo analítica se genera con el motor real a partir de 1440 mediciones sintéticas de una instalación ficticia y muestra el corte del historial; no se actualiza sola ni debe confundirse con telemetría en vivo. Sus probabilidades e intervalos son heurísticos, no calibrados. La sección de analítica también puede consultar FastAPI con token de acceso y distingue datos reales de simulados. El índice de calidad es ilustrativo, no una evaluación de potabilidad. El mapa es un esquema vectorial, sin geolocalización. La electroválvula muestra un estado de ejemplo y no envía órdenes. La analítica real requiere un access token emitido por el login existente. La pantalla completa de login y la conexión MQTT siguen pendientes.

Para reproducir el escenario (mismo seed, mismo corte y mismo JSON):

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\generate_demo.py
```

Se puede indicar `--as-of` con una fecha UTC ISO 8601 y `--seed` para otro escenario. Los archivos resultantes son `web/data/demo.json` (respuestas para la web) y `backend/fixtures/demo_measurements.json` (mediciones crudas para pruebas de ingestión y transformaciones). No mezclar estos datos con mediciones reales ni usarlos para entrenar o evaluar la precisión del modelo de producción; los resultados sobre una simulación solo validan la interfaz y las reglas frente a esa simulación. Al llegar datos reales, mantener `origen` separado, revisar calidad y continuidad, y evaluar cronológicamente con periodos no vistos antes de comunicar precisión.

Los recursos gráficos son SVG propios incluidos en el código. La implementación se divide en `index.html`, `styles.css` y `app.js`. El panel `analytics.js`/`analytics.css` consulta patrones, predicciones y alertas, permite guardar ejecuciones y resolver/ignorar alertas. Ver [configuración, ejemplos y límites](../docs/ANALITICA_IMPLEMENTACION.md). Servir por HTTP local y habilitar su origen en CORS para usar la API.

`dashboard.js` organiza las vistas y componentes conectados. `app.js` conserva los recursos visuales de demostración y las preferencias. Para validar: `node web/tests/smoke.cjs`, `node web/tests/analytics.cjs` y `node web/tests/demo.cjs` desde la raíz. Las pruebas cubren renderizado, consultas autenticadas, filtros, errores y respuestas fuera de orden; no sustituyen una inspección visual de escritorio/móvil.
