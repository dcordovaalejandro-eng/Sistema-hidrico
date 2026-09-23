# Yaku Insight — interfaz web

Primera versión visual basada en el mockup de referencia: navegación lateral, cinco indicadores, reservorio ilustrado, estado de tubería y ESP32, sensores, gráficos, calidad del agua, alertas y esquema de distribución. Diseño adaptable a escritorio, tablet y móvil.

La interfaz aplica la guía visual de Yaku Insight: azul profundo `#0B3D91`, turquesa `#00B4E6`, rosa amazónico `#F4A7B9`, verde selva `#4F8A58` y blanco niebla `#F7F7F7`. Usa Montserrat en títulos y marca e Inter en texto de lectura. Los iconos mantienen trazo redondeado. El símbolo en `assets/yaku-mark-derived.png` se extrajo de la imagen enviada en el chat; es un recurso derivado de presentación. Reemplazarlo por el PNG/SVG maestro de la marca cuando esté disponible para garantizar fidelidad perfecta.

## Abrir

Abrir `index.html` directamente en el navegador, o ejecutar desde la raíz del proyecto:

```powershell
python -m http.server 8080 --directory web --bind 127.0.0.1
```

Visitar `http://127.0.0.1:8080`. No requiere instalación de dependencias ni compilación. Las fuentes de Google son opcionales; sin internet se utiliza Arial.

## Funcionalidad

- Nueve vistas: resumen, patrones, predicción, riesgo futuro, alertas predictivas, historial/métricas, reservorios demo, sensores demo y configuración.
- Panel principal operativo con estados sin conexión, carga, error e historial insuficiente; no presenta indicadores ficticios.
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

Los indicadores originales, estados de conexión, alertas y series de demostración son simulados. La sección de analítica sí consulta FastAPI con token de acceso y distingue datos reales de simulados. El índice de calidad es ilustrativo, no una evaluación de potabilidad. El mapa es un esquema vectorial, sin geolocalización. La electroválvula muestra un estado de ejemplo y no envía órdenes. La analítica requiere un access token emitido por el login existente. La pantalla completa de login y la conexión MQTT siguen pendientes.

Los recursos gráficos son SVG propios incluidos en el código. La implementación se divide en `index.html`, `styles.css` y `app.js`. El panel `analytics.js`/`analytics.css` consulta patrones, predicciones y alertas, permite guardar ejecuciones y resolver/ignorar alertas. Ver [configuración, ejemplos y límites](../docs/ANALITICA_IMPLEMENTACION.md). Servir por HTTP local y habilitar su origen en CORS para usar la API.

`dashboard.js` organiza las vistas y componentes conectados. `app.js` conserva los recursos visuales de demostración y las preferencias. Para validar: `node web/tests/smoke.cjs` y `node web/tests/analytics.cjs` desde la raíz. Las pruebas cubren renderizado, consultas autenticadas, filtros, errores y respuestas fuera de orden; no sustituyen una inspección visual de escritorio/móvil.
