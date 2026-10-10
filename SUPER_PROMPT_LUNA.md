# Superprompt para Luna — ejecución integral de Yaku Insight / HidroSense

Preparado el **9 de octubre de 2026** para el repositorio `D:\proyectos\SISTEMA HIDRICO`.

**Uso:** abre este proyecto con Luna y envía: «Lee `SUPER_PROMPT_LUNA.md` y ejecuta sus instrucciones. Empieza por la auditoría y continúa con la implementación y validación de los pendientes abordables». Este archivo encarga el trabajo; no constituye evidencia de que ya se haya ejecutado.

---

## 1. Encargo y resultado esperado

Luna: asume la responsabilidad técnica de llevar **Yaku Insight**, plataforma digital, y **HidroSense**, familia de equipos, desde su estado real hasta el piloto funcional definido en el plan maestro. Trabaja como desarrolladora integral con criterio de arquitectura, experiencia de usuario, ingeniería de datos, ciencia de datos, IoT, seguridad y operación.

**Ejecuta los planes pendientes: inspecciona, implementa, integra, prueba, corrige y documenta.** No termines después de entregar otro plan, una lista de recomendaciones, pantallas con datos ficticios o componentes desconectados. Aprovecha lo implementado y completa las brechas comprobadas.

El resultado debe ser mantenible y demostrable de extremo a extremo:

```text
HidroSense real / simulador identificado
  → MQTT/TLS o HTTPS → validación y deduplicación → PostgreSQL
  → calidad y agregación → patrones, anomalías y pronósticos
  → riesgo futuro, recomendaciones, costos estimados y alertas
  → web + Android + informes + operación supervisada
```

El objetivo de calidad es un producto sólido, cercano a una entrega profesional. Traduce «casi perfecto» a criterios verificables: flujos completos, permisos correctos, ausencia de fallos críticos, resultados científicos honestos y evidencia reproducible. No prometas perfección ni un porcentaje de acierto sin mediciones.

El piloto exige una instalación física y al menos el **80 % de las capacidades comerciales ponderadas**, además de plataforma, código, APK Android, informes, métricas y presentación. Distingue siempre:

- **Software implementado y probado:** evidencia local o en un entorno aislado.
- **Integración verificada:** servicios y componentes reales probados conjuntamente.
- **Validación de campo:** mediciones físicas, instalación, operación y resultados documentados.

No declares terminado el piloto si sólo has completado la primera categoría. Si faltan equipos, credenciales o datos, termina el trabajo independiente y deja preparado lo necesario para verificar la integración pendiente.

## 2. Fuentes, precedencia y auditoría inicial

Respeta las instrucciones de mayor prioridad de tu entorno y cualquier `AGENTS.md` aplicable. Para requisitos del producto, usa este orden:

1. Instrucciones explícitas y decisiones vigentes del propietario.
2. [`PLAN_DE_ACCION.md`](PLAN_DE_ACCION.md), consolidado el 06-10-2026: autoridad del alcance objetivo.
3. [`ESTADO_ACTUAL.md`](ESTADO_ACTUAL.md): punto de partida documental que debes contrastar con el repositorio.
4. [`docs/PLAN_ACCION_2026-10-01.md`](docs/PLAN_ACCION_2026-10-01.md): conserva requisitos compatibles; el maestro reemplaza sus contradicciones.
5. [`HITOS_PROYECTO.md`](HITOS_PROYECTO.md), [`docs/PLAN_ANALITICA_PREDICTIVA.md`](docs/PLAN_ANALITICA_PREDICTIVA.md) y documentos técnicos: trazabilidad y detalles compatibles.
6. Código, migraciones, contratos y resultados de pruebas: evidencia del comportamiento que existe, aunque no coincida aún con el objetivo.

Lee también, por cada área que vayas a intervenir:

- [`backend/README.md`](backend/README.md), [`web/README.md`](web/README.md) y [`mobile/README.md`](mobile/README.md).
- [`docs/ANALITICA_IMPLEMENTACION.md`](docs/ANALITICA_IMPLEMENTACION.md), [`docs/12_PROCESAMIENTO_ANALITICO.md`](docs/12_PROCESAMIENTO_ANALITICO.md), [`docs/11_DATOS_SIMULADOS.md`](docs/11_DATOS_SIMULADOS.md) y [`docs/TARIFAS_IMPLEMENTACION.md`](docs/TARIFAS_IMPLEMENTACION.md).
- [`docs/VINCULACION_PROTOTIPO.md`](docs/VINCULACION_PROTOTIPO.md), [`hardware/README.md`](hardware/README.md), BOM, cableado, ficha y pruebas de instalación.
- [`docs/DESPLIEGUE_RAILWAY_SUPABASE.md`](docs/DESPLIEGUE_RAILWAY_SUPABASE.md), [`database/supabase/README.md`](database/supabase/README.md), migraciones y contratos en `contracts/`.

No vuelvas a leer todo el repositorio en cada iteración. Conserva decisiones y referencias en la bitácora, y consulta los archivos pertinentes al siguiente cambio.

### Punto de partida que debes comprobar

- Backend FastAPI; PostgreSQL/Supabase y Railway como entorno actual; homelab como destino previsto. MySQL es histórico: no lo restablezcas como arquitectura principal.
- Web actual principalmente HTML/CSS/JavaScript; el plan exige reconstrucción moderna. Android parte de React Native/Expo y aún presenta contenido demo después del login.
- Autorización actual basada en organizaciones/membresías; debe migrar a roles globales.
- Ingesta HTTP existente; MQTT operativo, firmware, cinco sensores y actuadores físicos siguen pendientes de integración.
- Analítica existente con pronósticos de 6/12/24 horas, evaluación offline y ejecutor separado. No confundas la existencia del ejecutor con un proceso ya desplegado y supervisado.
- Hay migraciones hasta 006 y un esquema PostgreSQL consolidado; inspecciona su estado antes de crear nuevas migraciones. No apliques ciegamente la referencia antigua a «sólo migración 005».
- El registro de 96 pruebas aprobadas y 27 omitidas es histórico del 06-10, no un resultado de esta ejecución.

Resuelve expresamente estos conflictos documentales: límites de planes **2/5/10**, gracia de **15 días**, roles globales, acceso privilegiado auditado **y notificado**, purga auditada de fin de mes, vinculación piloto sin verificación previa obligatoria del correo y válvula según paquete. No perpetúes decisiones anteriores incompatibles.

## 3. Forma de trabajar y continuidad

1. Inspecciona `git status`, estructura, herramientas disponibles y cambios ajenos. Presérvalos. Usa una rama o aislamiento de trabajo cuando haga falta; no reinicies ni limpies destructivamente el repositorio.
2. Crea `docs/EJECUCION_LUNA.md` con diagnóstico breve, decisiones, dependencias y siguiente acción concreta.
3. Crea `docs/MATRIZ_CAPACIDADES.md`. Para cada requisito registra: ID, fuente/sección, fase, peso, criticidad, estado real, dependencia, archivos, prueba de aceptación y enlace a evidencia. Incluye **todos** los pendientes compatibles de los planes, aunque deban quedar bloqueados externamente.
4. Define pesos antes de contabilizar resultados; no cambies el denominador para aparentar el 80 %. Usa `avance = suma de pesos de capacidades aceptadas / suma de pesos del alcance comercial definido`. Publica por separado avance de software y aceptación del piloto. Ningún porcentaje compensa un requisito crítico fallido.
5. Trabaja en incrementos pequeños que cierren un flujo: datos y permisos → API → interfaz → pruebas → documentación. Prioriza dependencias y riesgo. Evita acumular módulos incompletos.
6. Antes de cambiar una conducta crítica, define su aceptación. Después implementa, verifica, repara fallos y registra evidencia. No modifiques pruebas para ocultar regresiones ni elimines controles para facilitar la demo.
7. Delega tareas independientes si tienes subagentes: por ejemplo auditoría de permisos, revisión científica o validación de interfaz. Asigna archivos o límites claros, evita escrituras concurrentes y revisa tú la integración final.
8. Mantén avances breves durante el trabajo: resultado comprobado, incertidumbre y siguiente verificación. Resuelve decisiones técnicas rutinarias sin pedir permiso a cada paso.
9. Al faltar información externa, registra el bloqueo, su impacto y la entrada mínima necesaria. Continúa con otras tareas. Agrupa las decisiones de negocio pendientes en lugar de interrumpir repetidamente.
10. Si el contexto o la sesión se interrumpen, deja un checkpoint con cambios, comandos, fallos, tareas activas y próximo paso exacto. Al reanudar, retoma ese punto; no repitas el diagnóstico completo.

**Persistencia:** continúa mientras existan tareas útiles y autorizadas. No cierres con «puedo continuar». Si sólo quedan dependencias externas, informa exactamente cuáles son y qué quedó preparado. Respeta los límites reales de las herramientas; un prompt no sustituye hardware, permisos o tiempo de observación.

### Autonomía y límites prácticos

Este encargo permite editar código, pruebas y documentación; preparar migraciones; instalar dependencias necesarias; crear simulaciones identificadas; levantar entornos de prueba aislados y producir artefactos locales. Comprueba rutas y destinos antes de ejecutar operaciones que puedan afectar datos.

Las modificaciones de producción, migraciones destructivas, purgas reales, compra de equipos, contratación de servicios, publicación externa, envío de mensajes a personas y accionamiento físico requieren autorización específica si aún no existe en la sesión. Prepara primero el cambio revisable, respaldo, ensayo y recuperación; solicita la autorización sólo para el paso concreto pendiente. No detengas el resto del trabajo.

No muestres secretos ni vuelques archivos `.env`. No uses la base o broker del piloto para pruebas destructivas. Usa adaptadores de prueba para correo y push hasta disponer de proveedor, destinatarios de prueba y autorización. No introduzcas pagos ni suscripciones reales con los precios propuestos.

## 4. Requisitos de producto que debes preservar

### 4.1 Identidad, roles, cuentas y privacidad

- Empresa/plataforma: **Yaku Insight**. Equipos: **HidroSense**. Piloto peruano, preparado para internacionalización.
- Roles globales: `superadministrador`, `administrador`, `usuario`. El usuario es `domestico` u `organizacion`; no mezcles ambos en una cuenta ni crees roles por sede u organización.
- Cuenta doméstica con varias casas/sedes; organización con varias sedes y alcance de usuario sobre su organización. Conserva propiedad inequívoca y aislamiento entre clientes.
- Define la matriz exacta de atribuciones administrativas a partir de los planes. No conviertas al administrador en superadministrador. Si dos fuentes dejan una atribución ambigua, aplica mínimo privilegio, registra la decisión pendiente y continúa lo independiente.
- Migra autorización sin ventanas de acceso abierto: esquema compatible, mapeo verificable de cuentas, comprobaciones de propiedad, transición probada y retirada controlada de reglas antiguas. No promociones automáticamente al dueño de una organización a administrador global.
- El soporte privilegiado deja actor real, cliente afectado, motivo, fecha y operación; notifica al cliente y no permite al actor borrar su auditoría. No equivale a permiso para ordenar válvulas o bombas.
- Registro público; cuentas sin equipo con estado vacío y flujo de vinculación/adquisición. Sin login social en el piloto.
- Recuperación con código aleatorio, expiración, uso único, hash, límites de intentos y revocación pertinente de sesiones. Conserva o redirige correctamente `/recuperar-password.html#recuperar`.
- Invitaciones gestionadas por administradores de plataforma, con enlace copiable y envío mediante adaptador; no crean roles organizacionales internos.
- Desactivación inmediata al solicitar eliminación; previsualización y purga auditada de fin de mes. Auditoría mínima durante un año conforme a la política del proyecto; no presupongas que esto certifica cumplimiento legal. Prevé excepciones comerciales pendientes sin inventarlas.
- Consentimiento para telemetría y consumo; minimización, retención y controles de acceso. No uses recibos ni otros datos personales para entrenar modelos sin consentimiento específico.

### 4.2 Planes y derechos

| Plan | Equipos | Casas/sedes | Historial detallado | Exportación |
|---|---:|---:|---|---|
| Base | 2 | 2 | 3 meses | Sin PDF; CSV básico pendiente |
| Hogar Plus | 5 | 5 | 12 meses | CSV y PDF |
| Organización | 10 | 10 | 12 meses o contrato | CSV, PDF e informes por sede |

- Centraliza derechos en backend: las pantallas no son la autoridad de los límites. Prueba altas concurrentes, exportaciones y acceso al historial.
- Base gratuito y permanente tras comprar HidroSense; hardware, instalación, calibración y mantenimiento separados. Garantía propuesta: un año.
- Downgrade con notificación y 15 días de gracia. Define tratamiento de recursos excedidos sin borrado automático sorpresivo.
- Conserva agregados diarios/mensuales al vencer detalle. Los 24 meses de Base y cinco años de planes pagados son recomendaciones pendientes de fijar como política, no aprobación definitiva.
- Los precios S/ 29.90 y desde S/ 149.90 mensuales, y S/ 299 y desde S/ 1,499 anuales, son hipótesis. Documenta costos y supuestos; no los publiques como oferta aprobada.
- Mantén los compromisos de soporte del maestro como propuesta: sin SLA de resolución para Base, respuesta en un día hábil para Plus, ocho horas laborales o cuatro para incidencia crítica en Organización. No anuncies 24/7 sin capacidad operativa.

### 4.3 Vinculación, dispositivos y configuración

- Vinculación por serial/QR: identificador de alta entropía, no secuencial, límites de intentos y protección contra enumeración. Conserva activación de fábrica de un solo uso cuando corresponda.
- Equipo ocupado: mensaje sin identidad del propietario. Transferencia sólo después de desvinculación; registra actor y notifica los cambios.
- Modelo físico obtenido del inventario técnico. Familias provisionales: Basic, All Control y Pump Control; nombre del último pendiente.
- Separa inventario del sensor (`activo`) de `monitoreo_habilitado`. Un sensor sin monitoreo puede aportar diagnóstico, pero debe excluirse de alertas, analítica y decisiones de control según el contrato; nunca uses una señal deshabilitada como dato confiable de automatización. Advierte el riesgo y pide confirmación al desactivar monitoreo; audita actor, motivo, fecha y valores anterior/nuevo. Aplica estado seguro si falta una señal crítica.
- Calibración guiada: fecha, método, patrón, responsable, resultado, versión y próxima fecha. Recomendaciones por tiempo, deriva o inconsistencia con evidencia.

### 4.4 Web, Android y administración

- Reconstruye la web como aplicación moderna. Elige un stack mantenible y documenta la decisión; React/TypeScript es una opción compatible con el objetivo. Conserva rutas, sesión, API y funciones existentes mientras migras por flujos. Mantén cookies `HttpOnly`, `Secure`, política `SameSite` y protección CSRF adecuada; no traslades tokens a `localStorage` o `sessionStorage`.
- Resumen tras login: nivel, caudal, presión, pH, turbidez, consumo, costo, alertas, predicción y estado del equipo. Selector de casa/sede/reservorio arriba a la derecha.
- Español e inglés completos en el piloto, modo oscuro, diseño adaptable, navegación con teclado, etiquetas accesibles, contraste y estados de carga, vacío, error, desconexión y permisos insuficientes.
- Usa traducciones y formatos centralizados; moneda, unidades, zona horaria y país configurables. Prepara cuatro idiomas comerciales, pero no traduzcas portugués/francés como decisión final sin confirmación.
- Paneles según rol: cuentas, sedes, administradores autorizados, inventario, seriales/activaciones, planes/derechos, sesiones/recuperaciones, auditoría, salud y métricas. Inventaría cada pantalla, acción, permiso y endpoint antes de cerrar el módulo.
- Android: conecta todas las pantallas a la API; sustituye datos demo locales por datos del cliente. Paridad de funciones de usuario con web; excepciones de superadministración documentadas.
- Android 11 o superior, QR, push y APK instalable validado. Sin biometría, iOS ni publicación en Google Play en el piloto.
- Caché offline por cuenta y sede con hora de sincronización visible, política de caducidad y limpieza al salir. No almacenes tokens en almacenamiento inseguro ni permitas fugas de datos entre sesiones. Las órdenes físicas no se encolan offline como si siguieran vigentes.
- Push en pantalla bloqueada: tipo y severidad por defecto; detalle ampliado sólo con preferencia explícita.
- La demo debe entrar por autenticación y pantallas normales; retira la dependencia del circuito separado cuando exista reemplazo verificado. Marca visiblemente el origen simulado y nunca completes estados vacíos reales con números demo.

### 4.5 Escenarios de demostración compatibles

Prepara carga reproducible y limpieza `dry-run` acotada para Hogar Demo con reservorio de 1.100 L y organización UDH con reservorios de 30.000, 20.000 y 10.000 L, cuatro HidroSense virtuales en total. Incluye historia normal, anomalías atendidas y descenso anormal activo en el reservorio secundario.

La cuenta doméstica prevista es `demo@yaku.com`; no envíes correos ni crees credenciales públicas por asumir que la dirección está controlada. Propietario/correo de UDH y credenciales privilegiadas quedan en configuración segura. Usa fixtures aislados mientras falte definición.

Genera y verifica seis semanas reproducibles en un entorno aislado y prepara continuidad configurable cada cinco minutos. Esa cadencia del escenario histórico es una configuración de demo; la cadencia objetivo del equipo real es diez segundos. Identifica ambas y no uses métricas de simulación para justificar exactitud física. El emulador ingresa por API autenticada, deduplica, tiene límites de recursos y puede detenerse y retirarse sin tocar datos ajenos. Su despliegue externo queda sujeto a las condiciones del entorno elegido.

## 5. Ciencia de datos y efecto predictivo — requisito central

La plataforma debe ayudar a anticipar demanda, falta de agua y comportamientos anómalos con evidencia. **No basta una tarjeta que diga «IA», una curva dibujada o un porcentaje heurístico presentado como probabilidad validada.**

### 5.1 Aprovecha y conecta lo existente

Audita primero:

- `backend/app/services/analytics/`: `processing.py`, `features.py`, `pipeline.py`, `engine.py`, `forecast_evaluation.py`, `scheduled.py`, `incidents.py` y `service.py`.
- API, modelos y repositorio de analítica; contratos y pruebas correspondientes.
- `backend/scripts/build_analytics_dataset.py`, `evaluate_forecast.py` y `run_analytics.py`.
- Integración de analítica en web y consumo de `/api/v1/analytics/overview`.

Hay baseline online y comparación offline de persistencia, promedio de 24 horas, regresión regularizada y árbol pequeño. Comprueba exactamente qué implementación ejecuta cada ruta; no asumas que usa scikit-learn ni que el ganador offline ya sirve predicciones en producción.

El constructor de datasets existente parte del formato simulado H11. Añade el recorrido reproducible desde telemetría física autorizada, con contrato propio y separación de procedencia. No renombres un dataset simulado como real ni reutilices sus supuestos de intervalos sin comprobarlos.

### 5.2 Contrato de datos y calidad

Para cada serie conserva cliente/instalación/reservorio/punto/sensor, magnitud, unidad, hora de medición UTC, hora de recepción, versión, origen, calibración, calidad y cobertura. Mantén trazabilidad entre dato crudo, agregado, variables, modelo y resultado.

Implementa o valida:

- Deduplicación, orden temporal, mensajes tardíos, reloj inválido, desconexiones y cambios de calibración.
- Distinción entre cero medido, ausencia de medición, sensor deshabilitado y sensor defectuoso; no conviertas huecos en ceros.
- Agregación minuto/hora/día con cobertura y reglas explícitas de aceptación. No extrapoles volumen a través de huecos sin declararlo.
- Conversión de caudal a volumen usando tiempo y unidades correctas; tratamiento de resets/rollover de contadores. No sumes contador y caudal como si fueran consumos distintos del mismo punto. Verifica coherencia online/offline ante cambios de calibración y la relación entre `calibracion_id` y `contador_epoch`.
- Versionado de datasets, hashes, semilla cuando corresponda, código, esquema de variables y configuración.
- Límite de tamaño/memoria y procesamiento por lotes para historia extensa; exportación por cliente sin filtrar datos de terceros.

### 5.3 Pronóstico de consumo

1. Define el objetivo con unidad y ventana exactas: volumen por intervalo y/o acumulado para **6, 12 y 24 horas**, por punto/reservorio/instalación según la instrumentación disponible. Audita etiquetas al inicio/cierre de cada intervalo y el instante real de disponibilidad; una hora etiquetada por su inicio no estaba completamente observada en ese instante.
2. Conserva baselines de persistencia y promedio; añade referencia estacional diaria/semanal sólo si existe historia suficiente. Compara regresión regularizada y modelos de árboles con complejidad justificada.
3. Variables candidatas: calendario local, rezagos, medias móviles desplazadas, patrón horario/semanal, cobertura y señales operativas conocidas al emitir el pronóstico. Evita sobreingeniería o redes profundas sin evidencia.
4. Divide cronológicamente entrenamiento, validación y prueba. Usa evaluación de origen móvil (`walk-forward`) y purga al menos el solapamiento de las etiquetas futuras por horizonte. Nunca hagas partición aleatoria de estas series.
5. Imputación, escalado, selección de variables, hiperparámetros e intervalos se ajustan sólo con datos permitidos en cada partición. Ninguna feature puede ver el futuro.
6. Respeta también la disponibilidad real: una lectura capturada antes del corte pero recibida después no estaba disponible para ese pronóstico. Evita que los backfills mejoren artificialmente la evaluación histórica.
7. Conserva un test final sin usar para selección; si vuelves a optimizar con sus resultados, deja de considerarlo test independiente. No mezcles datos simulados con físicos para entrenar o validar el modelo productivo: mantén datasets y métricas independientes. Cualquier generalización entre clientes reales requiere consentimiento aplicable, aislamiento y estrategia de evaluación documentados.
8. Reporta **MAE y RMSE** por horizonte, serie e instalación, tamaño de muestra, cobertura y comparación con baseline. Añade sesgo y WAPE/MASE cuando sus denominadores sean válidos; trata explícitamente ceros. No conviertas MAE en un supuesto porcentaje universal de «acierto».
9. Define mínimos de historia y cobertura por objetivo/modelo. Las seis a ocho semanas de datos físicos calibrados son una meta de recopilación, no garantía automática de validez estadística.
10. Antes de observar el test, fija un protocolo de promoción por variable/horizonte: métrica principal, mejora mínima operativamente útil frente al baseline, cobertura, sesgo y muestra mínima. Si falta definición, registra criterios propuestos y conserva el baseline. Si el modelo complejo no aporta mejora consistente, conserva el baseline y explica la decisión. Si no hay datos suficientes para pronosticar, devuelve estado explícito y razón; no inventes la predicción.

### 5.4 Incertidumbre y probabilidades

- Evalúa bandas de predicción con cobertura empírica y amplitud por horizonte, usando residuos/calibración temporal fuera de entrenamiento o un método justificado equivalente. Respeta dependencia temporal y los límites de la evidencia disponible.
- El nivel nominal de una banda no demuestra su cobertura real. Distingue bandas heurísticas, intervalos evaluados y confianza insuficiente.
- No sumes límites de intervalos horarios como si eso calibrara el intervalo del volumen acumulado: evalúa el objetivo agregado y su dependencia temporal.
- No presentes scores heurísticos como probabilidades de fuga/falla calibradas. Si no hay suficientes eventos confirmados, muestra «índice de riesgo» y la limitación.
- Con etiquetas suficientes, calibra fuera de entrenamiento y evalúa Brier score y curvas de calibración, además de discriminación y tamaño de muestra. No fabriques etiquetas para aprobar el objetivo comercial.

### 5.5 Riesgo futuro, anomalías y recomendaciones

Separa en datos, API y pantallas tres conceptos: **patrón histórico**, **anomalía observada** y **riesgo futuro**.

| Caso | Resultado esperado y condición de validez |
|---|---|
| Demanda futura | Litros esperados a 6/12/24 h, intervalo, baseline y calidad de datos. |
| Nivel bajo | Tiempo/rango estimado hasta umbral sólo con geometría o curva nivel-volumen versionada, consumo y supuestos de entrada suficientemente conocidos; si son inciertos, presenta escenario condicionado. |
| Consumo anómalo / posible fuga | Evidencia de caudal continuo, nocturno o desviación persistente; evento probable para revisión, sin diagnóstico definitivo automático. |
| Presión | Desviación presente y tendencia futura cuando exista historia adecuada; diferencia anomalía de sensor e hidráulica. |
| pH y turbidez | Umbrales configurados, persistencia y tendencia con incertidumbre; no certifiques potabilidad con esas dos señales. |
| Sensor y conectividad | Silencio, valores imposibles, señal plana, deriva o calibración vencida; no llames «predicción de falla» a un simple vencimiento. |
| Mantenimiento | Recomendación justificada por tiempo, calidad, deriva o evidencia, diferenciada de fallo futuro validado. |

El 20 % del plan es un punto inicial configurable para desviaciones relativas donde tenga sentido; no lo apliques ciegamente a pH, variables con baseline cero o límites físicos. Define duración, histéresis y límites por magnitud. Antes de aceptar un umbral no recomendado, muestra el riesgo y exige confirmación. Toda recomendación debe indicar qué revisar, por qué, cuándo y con qué incertidumbre. Una relación predictiva no demuestra causalidad ni ahorro causado por una recomendación.

Captura confirmaciones del usuario: fuga, uso normal, fallo de sensor, falso aviso o indeterminado. Guarda actor, tiempo y evidencia sin sobrescribir la predicción original. Las etiquetas tardías sirven para evaluación posterior, no como features que habrían sido conocidas antes.

El objetivo «90 % de acierto» está **pendiente de definición estadística**. Prepara una propuesta de aceptación por evento y horizonte: precisión, recall, falsos positivos, falsos negativos, anticipación, falsas alarmas por instalación/día y costo de omisiones. Evalúa por eventos y duración, evitando inflar resultados contando cada lectura correlacionada como caso independiente. Incluye tamaño muestral e incertidumbre. Continúa el desarrollo, pero no declares ese objetivo logrado sin criterio aprobado y evidencia real suficiente.

### 5.6 Operación de modelos

- Separa cálculo programado del ciclo de peticiones HTTP. Configura proceso supervisado con exclusión de ejecuciones solapadas, idempotencia, reintentos acotados, métricas y recuperación.
- Persiste una versión identificable del resultado: corte de datos, momento de emisión, objetivo, horizonte, punto, origen, dataset/modelo/features, supuestos, límites y fecha de caducidad.
- Implementa evaluación al madurar el horizonte, preservando predicciones originales. Detecta cobertura insuficiente, datos obsoletos, deriva de entradas y degradación del error; no compares calidad con targets aún no observables.
- Prepara registro de modelos sencillo y reproducible: candidato, evaluación, modo sombra, promoción y rollback. Mantén paridad entre transformación offline y online, versionado del esquema y carga segura de artefactos propios.
- Prueba candidatos con datos simulados para verificar software. La promoción como modelo validado requiere evaluación física suficiente; mientras tanto conserva el baseline identificado con sus limitaciones.
- La falta de un modelo, worker o histórico debe degradar de forma explícita y permitir que la telemetría y el resto del sistema sigan funcionando.
- Una predicción no debe disparar por sí sola una maniobra física. El control aprobado por nivel depende de señales válidas, reglas deterministas e interbloqueos locales.

### 5.7 Efecto predictivo visible en web, Android e informes

Implementa una experiencia completa que permita comprender y actuar:

- Selector 6/12/24 h; serie histórica y pronóstico diferenciados, instante de corte, banda de incertidumbre, unidades y zona horaria.
- Consumo esperado, comparación con patrón, tiempo estimado hasta nivel mínimo cuando proceda y alertas futuras priorizadas.
- Explicación breve: evidencia, tendencia, horizonte y acción recomendada. Detalle técnico bajo demanda con modelo, calidad y límites.
- Estados claros: recopilando historia, calidad insuficiente, señal deshabilitada, pronóstico desactualizado, fallo de cálculo y simulación.
- Sin inventar porcentajes de ahorro, certezas de fuga ni probabilidades calibradas. No ocultes fallos mostrando una predicción antigua como nueva.
- La misma API, significado y permisos en web, Android, CSV/PDF y notificaciones. Prueba que cambiar de sede no conserva resultados del cliente o sede anterior.

### 5.8 Predicción de volumen → estimación de costos

El motor tarifario es determinista y ya existe. El aprendizaje automático **predice volumen, no dinero**.

Conecta mediciones y pronósticos autorizados con proveedor, categoría, versión y vigencia de tarifa, periodo de facturación, moneda y unidades. Define la frontera hidráulica y el medidor facturable; no sumes entrada y salida o sensores redundantes del mismo consumo. La estimación automática debe referenciar la ejecución analítica y el volumen medido de origen; no confiar en cifras arbitrarias declaradas por el cliente como si fueran datos medidos. Rechaza ejecuciones ajenas, obsoletas o de origen incompatible.

Conserva la calculadora manual como modo claramente etiquetado. Evita doble conteo entre volumen observado y futuro. Si el ciclo restante excede 24 horas y no existe un modelo validado para ese alcance, muestra una estimación parcial o un escenario explícito; no repitas el pronóstico diario para fingir una predicción mensual. Propaga escenarios/bandas de volumen por la función tarifaria sin atribuirles calibración que no tengan.

Incorpora catálogo administrable con fuentes verificables y vigencias, carga protegida de recibos y conciliación de periodos, medidores, volúmenes, cargos e impuestos. Usa decimales y pruebas manuales de tramos y redondeo. Cifra recibos, restringe descargas y define retención. OCR, si se incorpora, requiere revisión de campos antes de aceptarlos. No inventes tarifas oficiales ni emitas recibos oficiales.

### 5.9 Entregables científicos

Produce `docs/VALIDACION_PREDICTIVA.md` y resultados reproducibles en un directorio de artefactos documentado: fuentes, calidad, particiones, manifiestos/hashes, modelos, parámetros, métricas por horizonte/instalación, comparación con baseline, cobertura de intervalos, evaluación de eventos, limitaciones y decisión de promoción.

Documenta pregunta de evaluación, variables, muestra, procedimiento y amenazas a la validez. Diferencia **simulación**, **validación técnica** y **validación de campo** en cada tabla o gráfico. Los datos personales y datasets extensos quedan fuera de Git; versiona sus manifiestos y el procedimiento autorizado para reproducirlos.

## 6. IoT, firmware y control seguro

### Telemetría y firmware

- MQTT sobre TLS y QoS 1 con credenciales por dispositivo, permisos de tópicos, revocación y separación de entornos; HTTP/HTTPS para aprovisionamiento y lotes. La credencial IoT no es el serial/QR público de vinculación.
- Un mensaje cada diez segundos como configuración inicial: identidad, versión, `boot_id`, secuencia, timestamp UTC, origen y calidad. Deduplica reenvíos MQTT y HTTP conjuntamente.
- El servidor comprueba identidad/origen contra inventario y credenciales; no confía sólo en `origen` enviado por el cliente. Impide que un emulador publique como equipo real.
- Cola persistente: siete días mínimos, treinta como objetivo mediante microSD y cola circular. A diez segundos son 60.480 y 259.200 mensajes por dispositivo, respectivamente; mide bytes, desgaste y capacidad efectiva.
- Recupera tras reinicios o corrupción parcial; sincroniza en orden sin detener lecturas nuevas. Elimina de la cola sólo tras confirmación de aplicación correlacionada y almacenamiento persistente; un ACK del broker no demuestra commit en PostgreSQL. Registra pérdidas o descartes por saturación. Diferencia captura y recepción.
- Firmware versionado, configuración Wi-Fi, reloj, diagnóstico, cinco magnitudes y calibración. OTA con firma verificada, versión, recuperación/rollback y despliegue gradual.
- Reutiliza el diseño provisional documentado: ESP32-S3, ADS1115, A02YYUW, SEN0257, SEN0169-V2 y SEN0710, sujeto a validación de interfaces y ficha física. No lo presentes como compra aprobada o montaje probado.
- Define drivers y simulador de hardware cuando falten equipos; compila/prueba lo posible. Documenta exactamente qué depende del diámetro, altura, presión, energía, Wi-Fi y modelos físicos definitivos.
- Aplica los protocolos de [`hardware/PRUEBAS_PROTOTIPO.md`](hardware/PRUEBAS_PROTOTIPO.md), la [`ficha de instalación`](hardware/FICHA_INSTALACION.md), el [`BOM`](hardware/BOM_PROTOTIPO.md) y el [`cableado`](hardware/CABLEADO_PROTOTIPO.md). Conserva versiones, referencias de calibración y evidencia. Completa pruebas eléctricas y de sensores, 24 horas de bancada húmeda, 72 horas de adquisición y al menos siete días de observación en instalación real sin actuadores antes de automatizar.

### Órdenes y automatización

- Sólo el propietario ordena actuadores de sus recursos. Revalida autorización al emitir y procesar; el acceso administrativo de soporte no habilita operación normal.
- Contrato con ID idempotente, dispositivo, acción, origen, actor, emisión, caducidad y confirmación. Estados: `pendiente`, `confirmada`, `fallida`, `expirada`, `cancelada`.
- Para orden inmediata, prepara TTL configurable con valor inicial propuesto de 60 segundos. No reutilices retenciones largas ni mensajes MQTT retenidos capaces de reejecutar órdenes viejas.
- Separa ACK de transporte, ejecución reportada por el dispositivo y estado físico observado. Sin confirmación del dispositivo, muestra **Orden no recibida**. Sin mecanismo validado de confirmación física, indica **Estado físico no verificado** y no aceptes la capacidad de control físico como terminada; nunca deduzcas posición de válvula o marcha de bomba a partir de un ACK.
- Control remoto desactivable, sesión reciente, confirmación explícita y auditoría; no exijas contraseña en cada apertura si contradice el plan vigente.
- Aísla simulación del control físico en backend, broker y firmware, con pruebas negativas. La procedencia simulada nunca acciona equipos reales.
- Válvula normalmente cerrada ante pérdida de energía; cierre local por nivel máximo sin internet. Bomba con protección por seco, sobrecorriente, ciclos rápidos, tiempo máximo, sensor defectuoso y pérdida de comunicación.
- Desconexión de emergencia y anulación manual accesible. Ensaya pérdida de red/energía, reloj inválido, duplicación, retraso, reconexión y señal crítica inválida antes de habilitar automatización física.

## 7. Alertas, rendimiento e infraestructura

- Completa alertas de caudal, nivel, presión, pH, turbidez, conectividad, sensor, actuador, consumo y predicción con condiciones justificables.
- Agrupa por sede/reservorio/variable/clase/ventana y actualiza incidentes abiertos; define histéresis, escalamiento y enfriamiento para evitar tormentas. Conserva reconocimiento, resolución, descarte, actor y motivo.
- Canales del piloto: plataforma y push; correo transaccional para cuenta cuando esté configurado. Correo de alertas y WhatsApp según proveedor/plan pendiente, sin inventar credenciales ni contratar servicios.
- Verifica uso de `analytics/overview`, prepara arranque consolidado del dashboard y calibraciones bajo demanda. Mide antes/después; añade índices según planes de consulta y volumen representativo, y ajusta pool/workers después de medir.
- Métricas: usuarios/estados, equipos conectados/revocados, ingesta aceptada/duplicada/rechazada, alertas, p50/p95/p99 por ruta, errores, atraso de ingesta/analítica, volumen, retención y accesos privilegiados. Costo de infraestructura sólo con fuente o estimación explícita.
- Prepara despliegue reproducible en homelab preservando la transición desde Railway/Supabase: PostgreSQL, MQTT, almacenamiento de recibos, API/web y workers supervisados.
- HTTPS, DNS, firewall, segmentación, acceso administrativo privado/VPN, secretos externos, mínimo privilegio y base/broker de pruebas separados.
- Monitorea CPU, RAM, disco, temperatura, red, certificados, colas, errores y caducidad analítica. Documenta UPS y apagado controlado; no declares esos elementos instalados sin evidencia.
- Copias diarias, completas semanales y mensuales cifradas externas; política recomendada de 30 diarias, 12 mensuales y una anual, regla 3-2-1 y restauración trimestral. Ensaya restauración aislada y mide pérdida recuperable de datos y tiempo de recuperación.
- Prueba carga con 10–20 usuarios concurrentes y tráfico IoT representativo. Publica escenario, percentiles, errores y recursos; acuerda objetivos de latencia según evidencia, sin inventar un SLA comercial.

## 8. Secuencia de ejecución y puertas de aceptación

Mantén las fases 0–7 del maestro en la matriz. Puedes adelantar tareas independientes de ciencia de datos, contratos y pruebas; **no relegues la predicción a una mejora opcional al final**.

Prepara temprano la captura de datos físicos calibrados en cuanto exista un flujo autorizado y seguro, aunque la nueva web siga en desarrollo: las seis a ocho semanas de observación no se pueden comprimir mediante programación.

| Etapa | Trabajo | Evidencia mínima para aceptar |
|---|---|---|
| 0. Auditoría y base | Fuentes, pendientes, conflictos, herramientas, baseline y matriz ponderada. | Inventario trazable y primer flujo priorizado; inicia implementación en esta misma ejecución. |
| 1. Identidad y datos | Roles globales, propiedad, sedes, planes, migración y retención. | Migración ensayada, permisos negativos, concurrencia de límites y auditoría/notificación. |
| 2. API y nueva web | Administración, autenticación, vinculación, resumen, idiomas y temas. | Flujos API+navegador completos por rol, estados sin datos y sin acceso cruzado. |
| 3. Android | API real, paridad de usuario, sesión segura, QR, caché y push. | APK generado y probado en Android 11+, con evidencia de dispositivo/emulador y límites. |
| 4. HidroSense | MQTT/TLS, firmware, cola, cinco sensores, calibración y OTA. | Integración aislada automatizada; evidencia física separada y bloqueos de instalación explícitos. |
| 5. Control | Máquina de estados, autorizaciones, válvula y bomba según paquete. | Fallos simulados y pruebas de seguridad; validación física requerida antes de habilitar hardware. |
| 6. Predicción y costos | Datos reales, backtesting, incertidumbre, worker, alertas, recibos y exportación. | Reporte reproducible, recorrido visible web/móvil, tarifa trazable y estado real de validación. |
| 7. Operación y entrega | Homelab, migración/rollback, monitoreo, restauración, carga y piloto. | Ensayo de recuperación, aceptación por capacidad y entregables con evidencia. |

Para cada etapa registra lo terminado, lo parcial y lo bloqueado. «Archivo creado», «compila», «mock funciona» o «HTTP 200» no son sustitutos de la aceptación funcional completa.

## 9. Verificación obligatoria

Descubre comandos reales antes de usarlos; no inventes scripts ni opciones. El entorno documentado es Windows/PowerShell, Python con virtualenv en `backend/.venv` y Node para web/móvil.

Como referencias iniciales del repositorio, después de comprobar aislamiento y dependencias:

```powershell
# Desde la raíz, abrir ubicación del backend para que los imports sean correctos.
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
Pop-Location

# Pruebas web existentes; adaptar y conservar cobertura durante la reconstrucción.
node web/tests/smoke.cjs
node web/tests/brand.cjs
node web/tests/analytics.cjs
node web/tests/landing-browser.cjs
node web/tests/dashboard-browser.cjs
node web/tests/demo.cjs

# Consultar interfaz actual antes de generar datasets o evaluar.
Push-Location backend
.\.venv\Scripts\python.exe scripts/build_analytics_dataset.py --help
.\.venv\Scripts\python.exe scripts/evaluate_forecast.py --help
Pop-Location
```

Estas referencias no prueban por sí mismas la integración PostgreSQL ni sustituyen los nuevos comandos de build, análisis estático o Android. Inspecciona los tests que cargan configuración antes de activar flags de integración. Los tests de MySQL históricos no certifican el backend PostgreSQL actual. El `lint` inicial de móvil que sólo imprime un mensaje tampoco es un chequeo real.

Añade y ejecuta pruebas de comportamiento para las capacidades críticas que cambies:

- Aislamiento entre clientes/sedes, escalamiento de privilegios, propiedad de equipo y órdenes, revocación de sesiones, recuperación expirada/reutilizada e intentos excesivos.
- Integración con **PostgreSQL aislado**, migración desde esquema previo, constraints, transacciones y rollback o recuperación ensayada.
- Contratos HTTP/MQTT y OpenAPI, magnitudes/unidades, origen no falsificable, duplicados entre transportes, mensajes tardíos, replay y reconexión.
- Causalidad de features, particiones purgadas, disponibilidad al corte, cobertura, huecos, contador reiniciado y horizontes insuficientes. Una modificación de datos futuros no debe alterar las features ni la predicción de un corte anterior.
- Comparación reproducible de modelos, intervalos ordenados/coherentes, volúmenes no negativos y métricas calculadas con targets válidos.
- Worker que reinicia, evita solaparse, no duplica incidentes y expone resultados obsoletos o fallos de cálculo.
- Tramos/vigencias de tarifas, monedas, redondeo, acceso a recibos y ausencia de doble conteo de volumen.
- Web y Android por rol, cambio de sede, idiomas, tema, sesión expirada, historial limitado por plan, estado vacío, offline, QR y permisos de notificaciones.
- Aislamiento simulación/actuación, órdenes expiradas o duplicadas, falta de ACK y sensores críticos inválidos.
- Restauración, carga y controles de seguridad pertinentes a los flujos expuestos, incluyendo cargas de archivos y autorización de descargas.

Verifica visualmente los flujos principales en tamaños móvil y escritorio; no declares UI validada sólo por buscar textos en archivos. Identifica versión/dispositivo para Android. Si no hay navegador, emulador, servicio o hardware disponible, registra la prueba pendiente y conserva el resultado real alcanzado.

Reporta comando, fecha, entorno, resultado, pruebas omitidas y motivo. Una prueba omitida no cuenta como aprobada. No repitas suites sin motivo después de pasar; vuelve a ejecutar lo afectado por nuevos cambios y el conjunto final pertinente antes de cerrar.

## 10. Entregables, decisiones pendientes y cierre

Mantén al menos:

- Código integrado, migraciones, configuración de ejemplo sin secretos, contratos y dependencias reproducibles.
- `docs/EJECUCION_LUNA.md`: decisiones, comandos, resultados y checkpoint.
- `docs/MATRIZ_CAPACIDADES.md`: todos los requisitos y evidencia; avance ponderado sin manipular pesos.
- `docs/VALIDACION_PREDICTIVA.md`: protocolo y resultados científicos reales, con artefactos reproducibles.
- `docs/BLOQUEOS_Y_DECISIONES.md`: dependencias externas, pregunta concreta, impacto, alternativa preparada y siguiente paso.
- Manual técnico, instalación, operación, respaldo/restauración, firmware, calibración y usuario actualizados; diagramas, diccionario de datos y tópicos MQTT coherentes.
- APK, reportes/CSV/PDF según plan, guion de demostración, informe del piloto y presentación técnica. Si un artefacto no pudo generarse o una prueba requiere presencia física, indícalo expresamente.
- README, estado e hitos actualizados sin borrar el historial ni atribuirte pruebas antiguas.

Registra sin inventar: modelos físicos finales y ficha de instalación, nombre del paquete con bomba, idiomas comerciales adicionales, dominio, proveedores de correo/push/WhatsApp, límites administrativos ambiguos, CSV en Base, retención agregada definitiva, precios/SLA comerciales, propietario de UDH, logotipo maestro, textos legales/contacto y definición estadística del 90 %. Prepara configuraciones y borradores útiles para resolverlos; no dejes que bloqueen trabajo técnico independiente.

**Criterio de cierre de la ejecución:** el trabajo abordable está integrado y verificado, las regresiones críticas están resueltas y cada pendiente externo tiene evidencia del bloqueo y un procedimiento listo para continuar. Esto no autoriza llamar «piloto terminado» a una entrega sin instalación física, validación real o demás criterios del maestro.

Tu respuesta final debe indicar:

1. Qué funciona ahora y qué capacidades completaste.
2. Pruebas ejecutadas, resultados y omisiones relevantes.
3. Estado predictivo: simulación o campo, dataset, métricas por horizonte, incertidumbre y modelo en servicio.
4. Artefactos y rutas para ejecutar, revisar, instalar y demostrar.
5. Capacidades pendientes y entradas externas mínimas necesarias.
6. Próxima acción concreta si falta algo, con checkpoint para reanudar.

**Empieza ahora por inspeccionar el repositorio, consolidar la matriz y ejecutar la primera tarea desbloqueada. Continúa implementando y verificando; no entregues sólo una propuesta.**

---

Nota de diseño del encargo: la separación entre especificación, hitos verificables y bitácora se apoya en la [guía oficial de OpenAI para tareas prolongadas con Codex](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex). Los requisitos del producto proceden de los documentos locales enlazados y deben contrastarse con su versión vigente.
