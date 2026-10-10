# Yaku Insight / HidroSense — Síntesis para presentación académica

**Fecha de corte:** 10 de octubre de 2026.  
**Audiencia:** ingeniero, profesor del curso.  
**Propósito:** explicar el problema, justificar el diseño, mostrar evidencia de funcionamiento y defender el método de validación, especialmente de ciencia de datos.  
**Formato recomendado:** 16 diapositivas principales, 15–20 minutos, y 6 diapositivas de respaldo para preguntas.  
**Estado real:** prototipo de software parcialmente integrado, con pruebas locales y experimentos sintéticos; piloto físico y operación desatendida todavía no aceptados.

Este documento es una fuente autocontenida para producir la presentación en Work u otra herramienta. Los enlaces al repositorio son referencias de trazabilidad: una herramienta externa necesitará los archivos adjuntos para abrirlos. No hace falta abrirlos para comprender la narrativa o construir los gráficos tabulados aquí.

## 1. Recomendación de enfoque

Presentar el proyecto como una solución de ingeniería en desarrollo, cuya contribución combina instrumentación, trazabilidad de datos, interfaces y evaluación predictiva. La defensa debe responder cinco preguntas: ¿qué problema se aborda?, ¿cómo funciona?, ¿por qué se diseñó así?, ¿qué se ha comprobado?, ¿qué falta para aceptar el piloto?

Dedicar aproximadamente 3 minutos al problema y alcance, 6 al funcionamiento, 5 a ciencia de datos y evidencia, y 3 al estado y siguiente experimento. Reservar preguntas fuera de ese tiempo. Evitar convertir la exposición en un recorrido por todas las pantallas o en una promesa comercial.

**Título sugerido:** “Yaku Insight: monitoreo hídrico y evaluación predictiva con IoT”.  
**Subtítulo:** “Diseño, implementación y validación de un prototipo con equipos HidroSense”.

Completar antes de exportar: autor o integrantes, curso, profesor, institución y fecha de sustentación. No inventar estos datos.

## 2. Síntesis ejecutiva

Yaku Insight es una plataforma propuesta para observar el comportamiento de instalaciones hídricas domésticas y organizacionales. HidroSense es la familia de equipos físicos que conectaría sensores de caudal, nivel, presión, pH y turbidez con la plataforma. El sistema organiza mediciones, muestra tendencias, genera alertas y ofrece pronósticos para apoyar decisiones de revisión y mantenimiento. El repositorio contiene backend, web, aplicación Android, firmware y herramientas de simulación y evaluación. Hay pruebas locales y un experimento predictivo reproducible con datos sintéticos; todavía falta cerrar defectos de fiabilidad, integrar una instalación física calibrada y medir el desempeño real. El valor esperado es mejorar la visibilidad y anticipación operativa; el ahorro y la detección de fugas reales permanecen como hipótesis por validar.

**Explicación en 30 segundos:** “Nuestro proyecto conecta mediciones del agua con una plataforma que permite entender qué ocurre y estudiar qué podría ocurrir después. Integramos sensores, almacenamiento, visualización y pronósticos a 6, 12 y 24 horas. Ya tenemos implementación y pruebas de software, además de una evaluación con datos sintéticos. El siguiente paso es consolidar la fiabilidad y validar el sistema con mediciones físicas calibradas”.

## 3. Problemática y pregunta de ingeniería

### Situación que se busca atender

En una instalación sin instrumentación integrada, conocer el consumo, las variaciones de presión o el nivel de un depósito puede depender de inspecciones puntuales. Esto dificulta reconstruir eventos, distinguir cambios habituales de comportamientos anómalos y decidir cuándo intervenir. Son necesidades que el piloto debe verificar con sus usuarios; este documento no aporta una encuesta o medición de prevalencia.

| Necesidad | Consecuencia posible | Respuesta propuesta | Evidencia necesaria |
|---|---|---|---|
| Conocer el comportamiento durante el día | Revisión tardía o incompleta | Telemetría e historial | Comparar registros con mediciones de referencia |
| Entender consumos inusuales | Investigación manual extensa | Tendencias y alertas explicables | Eventos confirmados y falsas alertas por sitio-día |
| Planificar disponibilidad de agua | Decisiones con información limitada | Pronósticos y escenarios | Error y cobertura por horizonte en datos reales |
| Conservar trazabilidad | Dificultad para explicar incidentes | Hora, identidad, calidad y calibración | Auditoría de la cadena de datos |

**Pregunta principal:** ¿cómo integrar adquisición confiable, trazabilidad y análisis temporal para apoyar la supervisión de una instalación hídrica, y con qué evidencia evaluar esa integración?

**Pregunta predictiva:** ¿un modelo seleccionado sin utilizar información futura mejora frente a un baseline sencillo en datos no usados para entrenar ni seleccionar el modelo?

No añadir cifras de escasez, desperdicio, ahorro o pérdidas nacionales sin una fuente externa verificable. No atribuir al proyecto una reducción de consumo aún no medida.

## 4. Objetivos y criterios de éxito

**Objetivo general:** desarrollar y validar un piloto que transforme mediciones hídricas trazables en información operativa y pronósticos evaluables.

| Objetivo específico | Indicador propuesto | Condición de aceptación |
|---|---|---|
| Capturar mediciones identificables | Integridad, continuidad y calidad | Umbrales acordados antes del ensayo; calibración documentada |
| Transportar y persistir telemetría | Duplicados, pérdidas y recuperación | Pruebas de desconexión, reinicio, cola llena y confirmación |
| Mostrar información comprensible | Flujos completos y estados de error | Verificación web y Android en condiciones del piloto |
| Evaluar pronósticos | MAE, RMSE, sesgo, cobertura y amplitud | Comparación temporal contra baseline y prueba final reservada |
| Evaluar alertas | Precisión, recall, falsas alertas y anticipación | Eventos adjudicados independientemente del sistema |
| Aceptar el piloto | Matriz ponderada y puertas críticas | Plan exige al menos 80 % ponderado y cierre de condiciones críticas |

El 80 % es un requisito del plan, no el avance actual. Los umbrales de campo todavía no definidos deben acordarse antes de observar los resultados finales. Un número de pruebas aprobadas no sustituye la aceptación de una capacidad completa.

## 5. Alcance y límites

### Alcance del piloto previsto

- Una instalación física real, complementada con escenarios simulados explícitamente identificados.
- Cinco magnitudes objetivo: caudal, nivel, presión, pH y turbidez.
- Identificación del equipo, captura, almacenamiento, historial, visualización y alertas.
- Web y aplicación Android; pronósticos de caudal y consumo a 6, 12 y 24 horas.
- Evidencia técnica, reportes, documentación y presentación para evaluación.
- Perú como contexto inicial; español e inglés como objetivo del piloto, con internacionalización aún incompleta.

### Límites que deben quedar claros

- El prototipo no certifica potabilidad: pH y turbidez no sustituyen un análisis sanitario completo.
- No existe todavía evidencia de ahorro causado por recomendaciones ni detección anticipada de fugas reales.
- La arquitectura contempla ampliaciones con válvula o bomba; no presentar control automático seguro como capacidad física validada.
- El APK disponible es de prueba; no equivale a una publicación comercial o aceptación en dispositivo físico.
- El costo estimado depende de volumen y tarifa verificada; falta el flujo automático completo de pronóstico a costo. No se emiten recibos oficiales.
- Las funcionalidades comerciales, roles globales y procesos de retención siguen teniendo pendientes.

## 6. Interesados y responsabilidades

| Interesado | Necesidad o interés | Participación esperada |
|---|---|---|
| Usuario de vivienda | Entender consumo y estado de su instalación | Validar comprensión y utilidad de alertas |
| Responsable de una organización | Supervisar sitios y priorizar mantenimiento | Definir decisiones y criterios operativos |
| Propietario o responsable del sitio piloto | Continuidad y condiciones de instalación | Autorizar y coordinar el ensayo físico |
| Personal de mantenimiento | Ubicar y comprobar anomalías | Registrar intervenciones y confirmar eventos |
| Instalador y responsable de calibración | Instrumentación confiable | Montaje, patrones y ficha de calibración |
| Equipo de desarrollo | Fiabilidad, seguridad y evolución | Implementación, pruebas y documentación |
| Profesor evaluador | Coherencia técnica y evidencia reproducible | Revisar diseño, método, resultados y límites |
| Proveedor de agua y entidades competentes | Contexto tarifario y requisitos aplicables | Fuentes externas cuando corresponda; no socios confirmados |

No presentar una institución mencionada en una demostración como cliente, aliado o sitio piloto confirmado.

## 7. Cómo funciona el sistema

1. **Medir:** sensores generan señales relacionadas con el agua de la instalación.
2. **Contextualizar:** el dispositivo vincula lectura, tiempo, identidad y referencias necesarias para interpretar la medición.
3. **Conservar y transmitir:** el diseño usa una cola local para desconexiones y transporte autenticado. Su recuperación ante fallos todavía requiere correcciones y pruebas.
4. **Recibir y organizar:** servicios validan y almacenan mensajes y mediciones, conservando trazabilidad.
5. **Procesar:** se comprueba calidad y se construyen agregados y objetivos analíticos; los cambios de calibración y la llegada tardía deben tratarse coherentemente.
6. **Analizar y visualizar:** web y Android muestran estado, historial, alertas y pronósticos, con etiquetas de procedencia y limitaciones.
7. **Comprobar y aprender:** una persona verifica incidentes y registra resultados para evaluar utilidad y mejorar el sistema.

Este flujo describe el diseño completo. La existencia de piezas implementadas no demuestra que toda la cadena haya funcionado de extremo a extremo en campo.

### Esquema funcional para una diapositiva

```mermaid
flowchart LR
    A[Instalación hídrica] --> B[Sensores]
    B --> C[HidroSense / ESP32]
    C --> D[Recepción de telemetría]
    D --> E[Datos y trazabilidad]
    E --> F[Análisis y pronósticos]
    F --> G[Web / Android]
    G --> H[Revisión humana]
    H --> I[Eventos confirmados y evaluación]
```

**Rótulo obligatorio:** “Flujo de diseño; integración física pendiente de validación”. No dibujar una flecha desde el pronóstico hacia una bomba que sugiera actuación autónoma ya disponible.

## 8. Instrumentación y arquitectura

### Esquema físico conceptual

Mostrar un depósito, entrada y salida de agua. Ubicar nivel sobre la superficie, caudal y presión en puntos de tubería apropiados, y pH/turbidez en una cámara o bypass accesible. La posición final depende del sitio, sus condiciones hidráulicas y los fabricantes. No usar esta ilustración como plano de construcción.

| Magnitud | Unidad de presentación | Qué aporta | Cuidado de interpretación |
|---|---|---|---|
| Caudal | L/min | Flujo instantáneo | Requiere calibración y rango compatible |
| Nivel | cm o % | Altura disponible | Convertir a volumen requiere geometría del depósito |
| Presión | Unidad configurada, siempre visible | Condición hidráulica | No mezclar bar, kPa y MPa sin conversión |
| pH | Escala de pH | Seguimiento de una propiedad del agua | Calibración y mantenimiento del electrodo |
| Turbidez | NTU | Seguimiento de turbidez | No acredita por sí sola seguridad sanitaria |

El BOM provisional propone ESP32-S3, ADC externo, reloj, microSD, interfaz RS-485 y protecciones. Los componentes y su montaje aún necesitan validación en bancada. Evitar poner especificaciones de fabricante como si fueran exactitud medida del sistema.

### Arquitectura de referencia

```mermaid
flowchart LR
    subgraph CAMPO[Campo: montaje y aceptación pendientes]
      S[Sensores] --> ESP[ESP32 / firmware]
      ESP <--> SD[Cola microSD]
    end
    ESP -. MQTT con TLS / objetivo de integración .-> MQ[Broker]
    MQ -. integración operativa por validar .-> BR[Puente MQTT]
    BR --> API[Backend FastAPI]
    ESP -. HTTPS / aprovisionamiento y lotes .-> API
    API <--> DB[(PostgreSQL / Supabase)]
    API <--> AN[Servicios analíticos]
    API <--> WEB[Web HTML / CSS / JavaScript]
    API <--> APP[Android React Native / Expo]
```

Las flechas continuas muestran relaciones de diseño entre módulos presentes, no certificación de despliegue. Las discontinuas resaltan integraciones cuyo funcionamiento operativo sigue pendiente. Esta distinción debe aparecer en la leyenda.

| Capa | Tecnología o mecanismo | Justificación de diseño | Estado que se puede afirmar |
|---|---|---|---|
| Equipo | ESP32, sensores y almacenamiento local | Adquisición y continuidad durante desconexiones | Firmware y BOM; fiabilidad y montaje pendientes |
| Transporte | MQTT TLS QoS 1; HTTPS | Telemetría y operaciones de aprovisionamiento | Puente implementado; integración operativa por validar |
| Backend | Python / FastAPI | API, validación y servicios | Implementación con pruebas locales |
| Datos | PostgreSQL / Supabase | Relaciones, persistencia y trazabilidad | Arquitectura y trabajo local; no inferir producción aceptada |
| Web | HTML, CSS y JavaScript | Acceso desde navegador | Implementada parcialmente; traducción incompleta |
| Android | React Native / Expo | Acceso móvil | Pruebas de lógica y APK de prueba |
| Analítica | Baseline en línea; evaluación offline de candidatos | Comparar utilidad antes de promover complejidad | Experimento sintético; desempeño real no demostrado |

No reutilizar descripciones históricas de MySQL, una web completamente en React o un árbol desplegado como motor en línea. Tampoco confundir QoS 1 con entrega exactamente una vez en la base de datos: hacen falta identidad, deduplicación y confirmaciones coherentes.

## 9. Componente predictivo: qué significa y cómo se evalúa

### Tres preguntas diferentes

- **Descriptiva:** ¿qué está pasando y qué ocurrió? Mediciones, históricos y agregados.
- **Detección:** ¿el comportamiento actual requiere revisión? Reglas y anomalías, con posible falsa alarma.
- **Predictiva:** ¿qué valor podría observarse más adelante? Pronósticos con horizonte y error medible.

El “efecto predictivo” debe explicarse como apoyo anticipado a una decisión, sujeto a incertidumbre. Una variación prevista no demuestra una fuga; una alerta necesita verificación. La severidad heurística no es una probabilidad calibrada.

### Método científico del experimento disponible

Se evaluaron seis semanas sintéticas del generador H11, con 30 series entre caudal y consumo y horizontes de 6, 12 y 24 horas. La división fue cronológica: 70 % entrenamiento, 15 % validación y 15 % prueba sellada. Se compararon persistencia, promedio de 24 horas, regresión lineal regularizada y árbol de regresión poco profundo. El modelo se eligió con MAE de validación; la prueba quedó reservada para evaluación final.

```mermaid
flowchart LR
    A[Datos con captura y disponibilidad] --> B[Calidad y agregación temporal]
    B --> C[Entrenamiento: 70 %]
    C --> D[Validación: 15 % / selección]
    D --> E[Prueba sellada: 15 %]
    E --> F[MAE, RMSE, cobertura y amplitud]
    F --> G[Decisión de investigación]
```

**Rótulo:** “Evaluación offline con datos sintéticos; no promoción automática a producción”. Las ventanas deben usar únicamente información disponible en el origen del pronóstico. El pipeline offline incorpora controles temporales; la ruta en línea aún tiene brechas de disponibilidad y calibración identificadas en el diagnóstico.

### Métricas explicadas para la exposición

- **MAE:** promedio del tamaño absoluto del error, expresado en la unidad de la variable. Menor es mejor, sujeto al contexto.
- **RMSE:** penaliza con más fuerza los errores grandes; también conserva la unidad de la variable.
- **Cobertura:** fracción de observaciones que caen dentro de una banda predictiva.
- **Amplitud:** ancho de esa banda; una banda muy ancha puede cubrir mucho y ayudar poco a decidir.
- **Precisión y recall de alertas:** requieren incidentes reales adjudicados. No se deducen del MAE de consumo.

La ruta en línea usa baseline horario y un candidato de tendencia sujeto a un filtro; no debe confundirse con el árbol seleccionado en el experimento offline. Sus bandas son heurísticas y no están calibradas en campo.

### Qué resultado puede defenderse

En el experimento sintético, el modelo seleccionado tuvo menor MAE y RMSE agregados que el baseline en los seis grupos variable/horizonte. El árbol ganó en validación en 80 de 90 combinaciones. Esto acredita un procedimiento de comparación y un resultado dentro del simulador. No acredita “90 % de precisión”, ahorro real ni generalización a instalaciones físicas.

Para demostrar utilidad predictiva se necesitan datos físicos calibrados, correcciones de causalidad temporal, comparación con baseline, prueba reservada y registro independiente de eventos. Seis semanas reales son un punto de partida del protocolo, no garantía de suficiencia estadística. Las ventanas solapadas no equivalen a observaciones independientes.

## 10. Datos listos para generar gráficos

**Fuente de ambas tablas:** `docs/VALIDACION_PREDICTIVA.md`, evaluación offline del 9 de octubre de 2026. Son resultados documentados, no una nueva ejecución realizada para esta presentación.

### Gráfico 1: error por horizonte

Crear dos gráficos de barras agrupadas, uno por variable. Eje X: horizonte. Eje Y: MAE con su unidad. Dos series: baseline y modelo seleccionado. Eje de barras desde cero. No mezclar L/min y L en el mismo eje.

| Variable | Horizonte (h) | N de objetivos de prueba | MAE baseline | MAE seleccionado | RMSE baseline | RMSE seleccionado |
|---|---:|---:|---:|---:|---:|---:|
| Caudal (L/min) | 6 | 2163 | 1.2790 | 0.3908 | 2.0383 | 0.9892 |
| Caudal (L/min) | 12 | 2091 | 1.2270 | 0.4222 | 1.6601 | 1.0972 |
| Caudal (L/min) | 24 | 1914 | 0.6211 | 0.3161 | 1.5159 | 0.8974 |
| Consumo: objetivo consumo_l (L) | 6 | 2160 | 76.6657 | 23.4612 | 122.1897 | 59.3919 |
| Consumo: objetivo consumo_l (L) | 12 | 2088 | 73.6077 | 25.3542 | 99.5922 | 65.8786 |
| Consumo: objetivo consumo_l (L) | 24 | 1911 | 37.3188 | 18.9534 | 91.0227 | 53.8617 |

**Título:** “Menor error en la prueba sintética frente al baseline”.  
**Pie visible:** “H11 sintético · 6 semanas · prueba temporal reservada · no representa desempeño de campo”.

No interpretar `consumo_l` como consumo acumulado durante las próximas 6, 12 o 24 horas sin comprobar la definición exacta del objetivo del evaluador. El horizonte indica la anticipación respecto al origen. La caída del error a 24 horas no demuestra que anticipar más siempre sea más fácil; depende de los patrones simulados y las muestras evaluadas.

### Gráfico 2: cobertura de bandas

Usar dos paneles de puntos: uno para banda nominal 80 % y otro para 95 %. Dibujar en cada panel la línea de referencia nominal. No titularlo “porcentaje de acierto”.

| Variable | Horizonte (h) | Cobertura nominal 80 % observada | Cobertura nominal 95 % observada |
|---|---:|---:|---:|
| Caudal | 6 | 80.54 % | 93.67 % |
| Caudal | 12 | 79.48 % | 93.30 % |
| Caudal | 24 | 77.48 % | 95.45 % |
| Consumo | 6 | 80.51 % | 93.66 % |
| Consumo | 12 | 79.45 % | 93.30 % |
| Consumo | 24 | 77.76 % | 95.19 % |

**Mensaje:** “Las bandas requieren evaluar calibración y amplitud; varias coberturas quedaron bajo su nivel nominal”. Son bandas del experimento offline; no las del servicio en línea.

### Otros visuales pertinentes

| Visual | Información necesaria | Regla de honestidad |
|---|---|---|
| Serie observada y pronóstico con banda | Exportación real de un experimento identificable | No fabricar puntos; si faltan, usar esquema sin ejes numéricos |
| Mapa de interesados | Tabla de sección 6 | No dibujar alianzas confirmadas inexistentes |
| Mapa de estado por subsistema | Sección 11 | Usar categorías; no porcentajes de avance inventados |
| Secuencia de desconexión y recuperación | Diseño de cola y ACK | Rotular comportamiento esperado, pendiente de verificar |
| Hoja de ruta | Sección 13 | Fases por criterio de salida; sin fechas ficticias |

## 11. Qué está realizado y qué falta

| Área | Evidencia disponible al corte | Límite o pendiente material |
|---|---|---|
| Backend analítico | 58 pruebas seleccionadas aprobadas en el diagnóstico | No es una ejecución completa de todo el sistema |
| Android | 33 pruebas de lógica Node aprobadas; APK de prueba previo | No acredita funcionamiento nativo aceptado en campo |
| Contratos | 66 operaciones, 44 esquemas y 1.151 comprobaciones estructurales | No ejecuta los endpoints ni demuestra autorización efectiva |
| Web | Interfaces y verificaciones locales anteriores | Internacionalización incompleta; no equivale a aceptación integral |
| Firmware | Implementación y evidencia previa de compilación | Defectos de cursor, ACK, cola llena y concurrencia por corregir |
| Predicción | Backtest sintético reproducible a 6/12/24 h | Faltan datos reales y coherencia completa online/offline |
| Instrumentación | BOM, propuesta de montaje y pruebas previstas | Sin evidencia de instalación física calibrada aceptada |
| Operación y producto | Plan y matriz de capacidades | Roles, planes, retención e integración operativa pendientes |

**Dictamen para la sustentación:** existe avance sustancial de implementación y verificación local; el proyecto sigue siendo un prototipo parcialmente integrado. No está listo para operación desatendida ni aceptación del piloto.

La matriz mantiene 0/100 de capacidades totalmente aceptadas porque exige cerrar cada capacidad y sus condiciones. Ese valor no significa cero código o cero trabajo. Evitar usarlo como porcentaje de desarrollo en una barra de progreso.

### Riesgos técnicos para el anexo

1. Persistencia del firmware: una secuencia de fallo puede desalinear cursor y mensaje confirmado; faltan pruebas de inyección de fallos y bancada.
2. Recuperación: cola llena, corrupción y acceso concurrente necesitan corrección y validación.
3. Analítica retrospectiva: la ruta en línea debe respetar cuándo estuvo disponible cada lectura.
4. Calibración: el diagnóstico reprodujo un salto artificial entre calibraciones; una corrección posterior del mismo día descarta ese intervalo y cuenta con cuatro regresiones nuevas. Pasaron 46 pruebas de consumo, analítica y procesamiento. Esto no reemplaza la calibración física ni recalcula resultados históricos persistidos.
5. Entrega: faltan validación nativa Android, integración operativa y cierre de dependencias y flujos de producto.

Los primeros hallazgos de firmware provienen de revisión estática; no afirmar que se reprodujeron físicamente. El caso de calibración tiene una reproducción y corrección local documentadas. Las menciones anteriores a brechas de calibración describen el diagnóstico inicial: la derivación entre IDs distintos ya se corrigió; siguen pendientes validación física y disponibilidad temporal online.

## 12. Seguridad, control y responsabilidad

El diseño debe separar identidad del equipo, autenticación de usuarios, autorización sobre recursos y registro de acciones. El plan exige vinculación segura y trazabilidad de transferencias. La arquitectura contempla transporte protegido, pero el diagrama de TLS no demuestra que una instalación desplegada haya sido auditada.

El plan distingue soporte administrativo y permiso de actuación: el acceso de soporte no concede control sobre actuadores. Los roles globales y ciertos procesos de retención siguen pendientes. Presentar estos puntos como requisitos y estado de implementación, sin afirmar certificaciones o cumplimiento legal auditado.

Para la exposición, usar cuentas y datos de demostración, sin credenciales, identificadores personales, recibos ni direcciones de usuarios.

## 13. Hoja de ruta y experimento siguiente

| Fase | Trabajo | Criterio de salida |
|---|---|---|
| 1. Consolidación local | Reparar persistencia, ACK y paridad temporal/calibración | Pruebas de regresión y de fallos reproducibles aprobadas |
| 2. Integración controlada | Broker, API, almacenamiento y Android | Flujo extremo a extremo y errores esperados verificados |
| 3. Bancada | Montaje, calibración y pruebas eléctricas/hidráulicas | Ficha de calibración y recuperación documentadas |
| 4. Instalación piloto | Captura física y registro de eventos | Datos trazables y cobertura suficiente para el protocolo |
| 5. Evaluación real | Baseline, candidatos y prueba temporal reservada | Informe por horizonte, sitio y condiciones de calidad |
| 6. Aceptación | Revisar matriz y condiciones críticas | Cumplimiento documentado de los criterios acordados |

**Recursos a dimensionar:** sensores y electrónica, protecciones y montaje, patrones de calibración, conectividad y alojamiento, dispositivo Android, tiempo de instalación, mantenimiento y adjudicación de eventos. No insertar un presupuesto final sin cotizaciones y alcance aprobados.

**Decisión a solicitar al profesor:** retroalimentación y validación del alcance académico, los criterios de aceptación y el protocolo del siguiente experimento. No plantear una aprobación comercial como cierre principal.

## 14. Guion de 16 diapositivas principales

Cada fila puede convertirse en una fila de una tabla de trabajo. Las fuentes S1–S6 están definidas al final. Las frases son una base editorial, no la obligación de llenar toda la diapositiva de texto.

| N.º | Título con mensaje | Contenido principal | Visual recomendado | Nota de exposición y fuente |
|---:|---|---|---|---|
| 1 | Yaku Insight: observar y evaluar para anticipar | Título, autor, curso y estado de prototipo | Marca y esquema discreto agua–sensor–datos | Presentar Yaku como plataforma e HidroSense como equipo. S1 |
| 2 | La falta de registros dificulta explicar lo que ocurre | Inspección puntual, historial fragmentado, decisiones tardías | Secuencia de una necesidad de mantenimiento | Es una problemática a verificar en el piloto; sin cifras inventadas. Sección 3 |
| 3 | Usuarios y mantenimiento necesitan información distinta | Usuario, responsable del sitio, técnico, evaluador | Mapa de interesados alrededor de la instalación | Explicar quién decide y quién confirma un evento. S1 |
| 4 | El objetivo es una cadena de medición verificable | Adquirir, conservar, interpretar y evaluar | Cadena de cuatro objetivos con indicadores | Presentar criterios medibles, sin prometer ahorro. S1 |
| 5 | El piloto comienza con una instalación y cinco magnitudes | Alcance físico, web/Android y pronósticos | Delimitación de alcance y cinco variables | Control automático y potabilidad fuera de capacidades validadas. S1, S5 |
| 6 | Una lectura recorre siete etapas hasta una decisión | Flujo de la sección 7 | Diagrama de izquierda a derecha | Distinguir diseño de integración física comprobada. S1, S2 |
| 7 | HidroSense conecta el agua con el sistema digital | Sensores, ESP32, reloj y almacenamiento | Depósito conceptual con ubicación funcional de sensores | BOM provisional; no plano constructivo ni equipo fotografiado. S5 |
| 8 | La arquitectura separa adquisición, datos e interfaces | MQTT/HTTPS, FastAPI, PostgreSQL, web y Android | Arquitectura de sección 8 simplificada | Señalar enlaces por validar y tecnologías actuales. S1, S2 |
| 9 | La interfaz debe ayudar a investigar un cambio | Estado, histórico, alerta y revisión | Dos capturas auténticas con llamadas breves | Usar datos de demo rotulados; no fingir pantalla en vivo. S6 |
| 10 | Predecir exige definir horizonte e incertidumbre | Descripción, detección y pronóstico; 6/12/24 h | Línea temporal conceptual con pasado, origen y futuro | La severidad no es probabilidad; bandas online heurísticas. S2, S3 |
| 11 | Evaluamos sin usar el futuro para elegir el modelo | División 70/15/15, baseline y selección | Cronología entrenamiento–validación–prueba | Experimento sintético offline; explicar fuga temporal y límite online. S3 |
| 12 | El modelo elegido reduce error en el simulador | MAE baseline frente a seleccionado | Dos gráficos de barras de sección 10 | No extrapolar a campo; explicar unidades y diferencias por horizonte. S3 |
| 13 | La incertidumbre también necesita validación | Cobertura nominal y observada | Paneles de puntos con referencias 80 % y 95 % | Cobertura no es exactitud; anchos y dependencia temporal importan. S3 |
| 14 | Hay evidencia local y quedan brechas de integración | Pruebas, contratos, firmware y campo | Matriz compacta de estados con etiquetas | Dictamen honesto: prototipo parcialmente integrado. S2, S4 |
| 15 | El siguiente experimento une fiabilidad y medición real | Consolidación, bancada, piloto y evaluación | Hoja de ruta por criterios de salida | Mostrar tres riesgos principales y cómo se probarán. S2, S5 |
| 16 | La contribución debe demostrarse con evidencia de campo | Integración lograda, aprendizaje y siguiente decisión | Tres conclusiones y pregunta al profesor | Solicitar revisión del protocolo y criterios académicos. S1–S3 |

### Seis diapositivas de respaldo

| N.º | Tema | Contenido a preparar |
|---:|---|---|
| A1 | Detalle de instrumentación | Magnitudes, interfaces, calibración y limitaciones; BOM provisional |
| A2 | Fiabilidad de transmisión | Identidad, ACK, deduplicación, cola llena y prueba de corte eléctrico |
| A3 | Definición de métricas | MAE, RMSE, cobertura, amplitud y diferencia respecto a precision/recall |
| A4 | Reproducibilidad predictiva | Semilla, división temporal, candidatos, IDs y fuentes del experimento |
| A5 | Acceso y sostenibilidad | Requisitos de roles; planes Base/Hogar/Organización como diseño comercial pendiente, sin precios definitivos |
| A6 | Limitaciones y aceptación | Hallazgos priorizados, evidencia que falta y matriz de capacidades |

Para una exposición de 8 minutos, resumir en 8 diapositivas: portada, problema/interesados, alcance, funcionamiento/arquitectura, método predictivo, resultados sintéticos, estado real y siguiente experimento.

## 15. Demostración sugerida

Duración máxima de 90 segundos. Preparar previamente una instalación de demostración identificada como simulada. Mostrar una medición e historial, luego el pronóstico con su horizonte y finalmente una alerta que demande revisión. Explicar la diferencia entre lectura, estimación y decisión humana.

Solo demostrar un flujo después de ensayarlo. Si una función no funciona de extremo a extremo, explicarla mediante el esquema y su estado. Conservar capturas o un video corto del ensayo como respaldo, identificados con fecha y entorno. No depender de servicios externos durante toda la defensa.

## 16. Instrucciones de diseño y producción visual

**Dirección visual propuesta, no manual oficial de marca:** fondo claro, azul oscuro para estructura, cian para agua y datos, ámbar para pendientes. Usar además etiquetas de texto: el color solo no comunica el estado. Formato 16:9; tipografía sans serif; títulos preferiblemente de 32–42 pt y cuerpo de 20–26 pt. Fuentes y notas legibles. Evitar párrafos extensos y más de una idea principal por diapositiva.

Usar diagramas y gráficos editables. Las capturas deben ser auténticas. La marca disponible en `web/assets/yaku-mark-derived.png` es una marca derivada del proyecto; confirmar su uso como versión de presentación, sin llamarla logotipo maestro aprobado. No rehacerla mediante generación de imágenes.

### Recursos visuales a producir

| Recurso | Medio recomendado | Instrucción |
|---|---|---|
| Funcionamiento y arquitectura | Formas nativas editables | Convertir Mermaid en bloques y conectores, conservando leyenda |
| Error y cobertura | Gráficos editables con tablas de sección 10 | Conservar unidades, etiquetas y advertencia de simulación |
| Instalación hídrica | Ilustración conceptual | Usar prompt inferior y añadir etiquetas editables |
| Interfaz | Captura real del proyecto | Datos de demo, fecha y estado visibles |
| Roadmap y stakeholders | Diagrama editable | Sin porcentajes, fechas o alianzas inventadas |

**Prompt para ilustración conceptual:** “Ilustración técnica limpia de una instalación hídrica pequeña con depósito, entrada y salida de tubería, sensor de nivel superior, puntos de medición de caudal y presión, cámara accesible de muestreo para pH y turbidez y gabinete electrónico externo. Perspectiva isométrica sencilla, fondo blanco, tonos azul oscuro y cian, gran espacio para etiquetas. Sin texto, sin logotipos, sin cables eléctricos de potencia expuestos, sin marcas comerciales. Debe parecer un esquema conceptual, no una fotografía de un piloto instalado”.

Añadir fuera de la imagen: “Ilustración conceptual; ubicación y montaje sujetos a validación”. Ninguna imagen generada sirve como evidencia de construcción o prueba.

## 17. Prompt listo para pegar en Work

Copiar este bloque y adjuntar este Markdown. Si la herramienta permite organizar una tabla de producción, usar primero las filas de la sección 14 como tareas. Adjuntar después capturas reales y la marca disponible cuando se requieran; no son necesarias para elaborar el guion inicial.

```text
Actúa como diseñador de presentaciones académicas y editor técnico de ingeniería.
Usa el Markdown adjunto como fuente principal sobre Yaku Insight / HidroSense.
La audiencia es un ingeniero, profesor del curso. El objetivo es sustentar el
problema, diseño, funcionamiento, alcance, interesados, pruebas y componente
predictivo con rigor, claridad visual y límites explícitos.

Produce:
1. Una presentación en español, formato 16:9, de 16 diapositivas principales
   para 15–20 minutos y 6 diapositivas de respaldo, siguiendo la sección 14.
2. Notas del expositor para cada diapositiva con explicación, transición,
   procedencia de datos y limitación relevante. La narrativa debe ser natural.
3. Diagramas editables de funcionamiento, arquitectura e instrumentación
   conceptual. Gráficos editables de MAE y cobertura con los valores exactos
   de la sección 10; conservar también sus tablas de datos.
4. Un PPTX editable y un PDF de revisión, si tus herramientas permiten
   generarlos. Si no, entrega el guion y los recursos disponibles sin afirmar
   que creaste archivos inexistentes.
5. Una lista breve de campos por completar y recursos visuales faltantes.

Reglas:
- Usa títulos concretos y poco texto; explica el detalle en las notas.
- Distingue DISEÑO, IMPLEMENTACIÓN, PRUEBA LOCAL, SIMULACIÓN y VALIDACIÓN
  DE CAMPO. No cambies resultados sintéticos por resultados reales.
- El piloto físico no está aceptado. Hay defectos de fiabilidad pendientes.
- No prometas 90 % de precisión, ahorro demostrado, detección validada de
  fugas, potabilidad ni control autónomo seguro.
- No confundas el árbol del experimento offline con el motor en línea.
- Etiqueta resultados H11 como sintéticos en la propia diapositiva.
- No fabriques series temporales, capturas, fotografías de instalación,
  clientes, alianzas, fechas, presupuestos, nombres o porcentajes de avance.
- Respeta las unidades. No interpretes consumo_l como acumulado del horizonte
  sin verificar la definición. Cobertura no significa porcentaje de acierto.
- Conserva fuentes internas S1–S6 en las notas y caveats materiales visibles.
- Usa imágenes generadas solo como ilustraciones conceptuales identificadas.
- No rellenes información personal desconocida: usa [POR COMPLETAR].
- Verifica desbordes, legibilidad, coherencia de cifras y que los gráficos
  coincidan con las tablas. Renderiza y revisa todas las diapositivas si es posible.

El cierre debe invitar al profesor a revisar alcance, criterios de aceptación
y protocolo de validación. Prioriza calidad técnica sobre lenguaje comercial.
```

## 18. Preguntas probables del profesor

| Pregunta | Respuesta defendible |
|---|---|
| ¿Qué construyeron realmente? | Módulos de software, firmware, interfaces y herramientas de evaluación con evidencia local; montaje y aceptación física pendientes. |
| ¿Qué aporta ciencia de datos? | Un método para comparar pronósticos contra referencias simples, medir error e incertidumbre y evitar selección con información futura. |
| ¿Por qué no basta el modelo con menor error? | Debe generalizar, disponer de información a tiempo, mantener calibración y aportar utilidad operativa; el simulador no demuestra esas condiciones. |
| ¿Por qué usar datos sintéticos? | Permiten ensayar el pipeline reproduciblemente antes del piloto; no sustituyen datos físicos ni prueban eficacia real. |
| ¿Cómo evitan fuga de información? | División temporal y disponibilidad por origen en el pipeline offline; la ruta en línea aún requiere corregir brechas documentadas. |
| ¿Qué pasa si se corta Internet? | El diseño usa una cola local; existen defectos pendientes y falta demostrar recuperación bajo fallos y cortes de energía. |
| ¿Cómo demostrarían una fuga? | Con eventos independientes confirmados y métricas de alertas; un pronóstico de consumo no basta. |
| ¿Cómo medirían ahorro? | Con un protocolo que controle ocupación, hábitos, estacionalidad y otras causas; todavía no existe evidencia causal de ahorro. |
| ¿Cuál es la siguiente prioridad? | Corregir fiabilidad y coherencia analítica, integrar en entorno controlado y pasar a bancada calibrada. |

## 19. Fuentes internas y reglas de trazabilidad

| ID | Fuente | Uso |
|---|---|---|
| S1 | [PLAN_DE_ACCION.md](../PLAN_DE_ACCION.md) | Visión, alcance objetivo, actores y aceptación |
| S2 | [DIAGNOSTICO_REALIZADO_2026-10-10.md](DIAGNOSTICO_REALIZADO_2026-10-10.md) | Estado actual, pruebas recientes y defectos |
| S3 | [VALIDACION_PREDICTIVA.md](VALIDACION_PREDICTIVA.md) | Método, métricas y límites de evaluación offline |
| S4 | [MATRIZ_CAPACIDADES.md](MATRIZ_CAPACIDADES.md) | Aceptación de capacidades; no porcentaje de código |
| S5 | [BOM_PROTOTIPO.md](../hardware/BOM_PROTOTIPO.md), [PRUEBAS_PROTOTIPO.md](../hardware/PRUEBAS_PROTOTIPO.md) | Instrumentación propuesta y verificación física |
| S6 | [dashboard.html](../web/dashboard.html), [demo.html](../web/demo.html) | Pantallas del proyecto; ensayar antes de capturar |

Para afirmaciones sobre lo que funciona actualmente, priorizar el diagnóstico reciente sobre descripciones aspiracionales o históricas. El plan establece objetivos; no prueba su cumplimiento. Esta síntesis no incorpora estadísticas externas ni comprueba nuevamente fichas de proveedores.

Trazabilidad del experimento: dataset `7a97b47137ec8649e817dda2fff70b254008fd80352b06cabfd77c1076b7b889`; evaluación v3 `f67c0bc407ec8e442c8b7b1a44652f6ad2aad201a37539c05bd741522ef378cc`. Los artefactos grandes están documentados bajo `backend/outputs/`, excluidos de Git. Si se necesita reproducibilidad fuera del repositorio, exportarlos con sus manifiestos y parámetros.

## 20. Revisión antes de presentar

- [ ] Autor, curso, profesor e institución completados correctamente.
- [ ] Cada resultado identificado como local, sintético o físico según corresponda.
- [ ] Gráficos coinciden con las tablas; unidades y leyendas legibles.
- [ ] Diagrama de arquitectura distingue módulos e integraciones pendientes.
- [ ] No aparecen promesas de precisión, ahorro, potabilidad o autonomía sin evidencia.
- [ ] Capturas y demostración ensayadas; respaldo preparado.
- [ ] Riesgos materiales visibles y detalles disponibles en anexos.
- [ ] Fuentes y notas del expositor incluidas.
- [ ] Archivo editable y exportación visual revisados diapositiva por diapositiva.
- [ ] Exposición ensayada dentro del tiempo disponible.

### Actualización técnica posterior al diagnóstico
El mismo 10 de octubre se implementaron filtros de recepción/actualización y disponibilidad por origen en la ruta online. Pasaron 53 pruebas locales y una integración PGlite de recepción tardía. Las menciones previas de esta brecha describen el diagnóstico inicial; subsisten limitaciones de versionado de agregados y falta ampliar integración. No constituye validación predictiva de campo.

