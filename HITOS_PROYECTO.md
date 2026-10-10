# Hitos para completar el Sistema Hídrico Inteligente

Avance 2026-09-23: implementado el baseline de analítica, patrones y alertas predictivas, con API y panel web conectado. Ver [alcance, pruebas y activación](docs/ANALITICA_IMPLEMENTACION.md). Esto adelanta parte de los hitos 15/16; no cierra la ingesta IoT ni la validación con datos reales.

## Propósito

Este documento organiza el desarrollo del Sistema Hídrico Inteligente en hitos verificables. El proyecto está orientado a múltiples tipos de usuarios y organizaciones, y debe ofrecer tanto una página web responsiva como un aplicativo móvil, ambos conectados a un backend común.

El avance debe distinguir siempre entre funcionalidades **planificadas**, **en desarrollo**, **implementadas**, **validadas** y resultados obtenidos con datos **simulados**.

## 1. Definir formalmente el alcance del MVP

### Actividades

- Identificar los tipos de organizaciones e instalaciones atendidas.
- Definir los usuarios objetivo y sus necesidades prioritarias.
- Establecer qué funciones forman parte del MVP y cuáles quedan para fases posteriores.
- Definir los roles iniciales: administrador, operador, analista y lector.
- Establecer criterios medibles de aceptación.

### Criterio de cierre

Documento de alcance aprobado, con funciones incluidas, exclusiones, actores y criterios de aceptación.

## 2. Definir los requisitos del sistema

### Actividades

- Documentar requisitos funcionales de la web, aplicativo móvil, backend e IoT.
- Definir requisitos de seguridad, disponibilidad, rendimiento y trazabilidad.
- Elaborar la matriz de permisos por rol.
- Redactar historias de usuario y casos de uso.

### Criterio de cierre

Requisitos priorizados y trazables hacia los casos de uso del MVP.

## 3. Diseñar la arquitectura técnica

### Actividades

- Diseñar la página web y el aplicativo móvil como clientes de una API común.
- Integrar FastAPI, MySQL, MQTT/Mosquitto, servicios analíticos y ESP32.
- Separar telemetría, lógica de negocio, Machine Learning, alertas y control.
- Crear diagramas de componentes, despliegue y flujo de datos.

```text
Página web ─────┐
                ├── API FastAPI ── MySQL / MQTT / Machine Learning
Aplicativo móvil┘
```

### Criterio de cierre

Arquitectura documentada, coherente con el MVP y aceptada antes de implementar componentes avanzados.

## 4. Validar el modelo de datos

### Actividades

- Revisar las tablas del diseño MySQL actual.
- Confirmar las relaciones multiusuario y multiorganización.
- Verificar claves foráneas, índices, restricciones y nomenclatura.
- Corregir problemas de codificación de caracteres.
- Crear el diagrama entidad-relación y el diccionario de datos.

### Criterio de cierre

Modelo entidad-relación consistente, normalizado y alineado con los requisitos del MVP.

## 5. Preparar la base de datos reproducible

### Actividades

- Crear SQL ejecutable en MySQL 8.4.
- Incorporar migraciones versionadas.
- Crear datos semilla para roles y catálogos.
- Documentar instalación, actualización, copia de seguridad y restauración.

### Criterio de cierre

La base de datos puede instalarse desde cero de forma repetible y supera las pruebas de integridad referencial.

## 6. Definir los contratos de comunicación

### Actividades

- Especificar el contrato REST de la API.
- Definir el formato JSON de telemetría IoT.
- Establecer la convención de tópicos MQTT.
- Definir unidades, timestamps UTC, identificadores y versiones.
- Documentar reglas de idempotencia, validación y manejo de errores.

### Criterio de cierre

Contratos versionados con ejemplos válidos, inválidos y respuestas de error esperadas.

## 7. Construir el backend base

### Actividades

- Crear una estructura modular con FastAPI.
- Configurar variables de entorno y conexión con MySQL.
- Implementar modelos, repositorios, servicios y endpoints.
- Generar documentación OpenAPI.
- Añadir manejo centralizado de errores y registros operativos.

### Criterio de cierre

API ejecutable, documentada y conectada a la base de datos mediante una configuración reproducible.

## 8. Implementar autenticación y autorización

### Actividades

- Implementar inicio de sesión seguro y tokens de acceso.
- Almacenar contraseñas mediante un hash adecuado.
- Aplicar permisos por organización, instalación y rol.
- Auditar accesos y operaciones sensibles.
- Impedir accesos cruzados entre organizaciones.

### Criterio de cierre

Pruebas automatizadas demuestran que cada rol accede únicamente a los recursos y operaciones autorizados.

## 9. Implementar la gestión administrativa

Estado: API del MVP implementada y probada; ver [evidencia y límites](docs/09_GESTION_ADMINISTRATIVA.md). Pendientes las interfaces, validación SMTP real y actuadores P1; no se declara cerrado el alcance ampliado.

### Actividades

- Gestionar organizaciones, usuarios, roles y membresías.
- Gestionar instalaciones, reservorios y puntos de medición.
- Registrar dispositivos, sensores, calibraciones y actuadores.
- Administrar configuraciones operativas y estados de activación.

### Criterio de cierre

Los recursos principales pueden crearse, consultarse, actualizarse y desactivarse respetando permisos e integridad.

## 10. Implementar la ingesta de mediciones

### Actividades

- Implementar inicialmente la recepción mediante HTTP.
- Añadir posteriormente la recepción mediante MQTT.
- Validar dispositivo, sensor, magnitud, unidad, timestamp y rango físico.
- Evitar duplicados mediante `boot_id` y número de secuencia.
- Registrar explícitamente si el origen es real o simulado.

### Criterio de cierre

Las mediciones válidas se almacenan una sola vez y las inválidas quedan rechazadas o marcadas con evidencia del error.

## 11. Crear datos simulados trazables

Estado: generador offline y muestra reproducible implementados; ver [escenarios, trazabilidad y pruebas](docs/11_DATOS_SIMULADOS.md). Incluye hogar, universidad y comercio con cinco escenarios cada uno. No constituye validación con sensores reales ni cierre de la integración IoT.

### Actividades

- Generar escenarios normales para diferentes tipos de instalación.
- Simular picos, consumo nocturno, posibles fugas y fallos de sensores.
- Utilizar semillas reproducibles.
- Marcar todos los registros simulados de manera explícita.
- Documentar los supuestos y límites de la simulación.

### Criterio de cierre

Dataset reproducible, documentado y claramente separado de cualquier medición real.

## 12. Construir el procesamiento analítico

Estado: pipeline offline versionado implementado, con agregados minuto/hora/día, cobertura por intervalo, features causales y datasets separados. Ver [contrato, ejecución y límites](docs/12_PROCESAMIENTO_ANALITICO.md). Integrado con los archivos del hito 11; la ejecución periódica en servidor queda pendiente.

### Actividades

- Limpiar y validar las series temporales.
- Crear agregaciones por minuto, hora y día.
- Calcular cobertura y calidad por intervalo.
- Generar variables temporales, rezagos y medias móviles.
- Separar los datasets para forecasting y detección de anomalías.

### Criterio de cierre

Pipeline reproducible que transforma mediciones crudas en datasets analíticos verificables.

## 13. Desarrollar la página web

Estado: dashboard conectado implementado y verificado localmente en Chrome con API controlada; acceso, organizaciones, infraestructura, consultas, alertas y configuración. Ver [ejecución, pruebas y pendientes](docs/13_PAGINA_WEB.md). Pendiente validación integral con PostgreSQL/Supabase y equipos reales.

### Actividades

- Crear una interfaz responsiva adaptada a cada rol.
- Mostrar consumo, nivel de reservorios y estado de dispositivos.
- Incorporar administración de organizaciones e instalaciones.
- Mostrar alertas, tendencias, comparaciones y reportes.
- Identificar visualmente el origen real o simulado de los datos.

### Criterio de cierre

Los flujos principales del MVP funcionan en navegadores compatibles y respetan los permisos del usuario.

## 14. Desarrollar el aplicativo móvil

### Actividades

- Seleccionar la tecnología después de validar los requisitos móviles.
- Implementar autenticación y acceso según permisos.
- Mostrar resúmenes de consumo, reservorios y dispositivos.
- Incorporar alertas y notificaciones.
- Habilitar acciones manuales únicamente cuando estén autorizadas y protegidas.

### Criterio de cierre

El aplicativo ejecuta los flujos móviles prioritarios consumiendo la misma API y reglas de negocio que la web.

## 15. Implementar la detección inicial de anomalías

Estado: detector inicial implementado con consumo elevado persistente, consumo nocturno y flujo continuo observado con umbral explícito, evidencia y duración. Las reglas predictivas de nivel, presión y calidad permanecen separadas. Ver [implementación y límites](docs/ANALITICA_IMPLEMENTACION.md), [motor](backend/app/services/analytics/engine.py) y [pruebas reproducibles](backend/tests/test_analytics.py). Pendiente validación con sensores reales; no se diagnostican fugas como certeza.

### Actividades

- Crear reglas estadísticas comprensibles.
- Detectar flujo continuo, consumo nocturno y desviaciones históricas.
- Conservar la evidencia que originó cada evento.
- Expresar los resultados como anomalías o comportamientos compatibles con una posible fuga.

### Criterio de cierre

El detector puede evaluarse con escenarios reproducibles y nunca presenta una posible fuga como certeza no verificada.

## 16. Implementar y evaluar el forecasting

Estado: comparación offline reproducible implementada para persistencia, promedio de 24 h, regresión lineal regularizada y árbol de regresión pequeño. Separa cronológicamente entrenamiento, validación y prueba con purga por horizonte; reporta MAE/RMSE por serie e instalación para 6/12/24 h. El modelo de producción permanece en el baseline anterior hasta validación con datos reales. Ver [evaluación y uso](docs/ANALITICA_IMPLEMENTACION.md) y [pruebas](backend/tests/test_forecast_evaluation.py).

### Actividades

- Crear una línea base de persistencia o promedio histórico.
- Evaluar regresión lineal y modelos basados en árboles.
- Separar temporalmente los conjuntos de entrenamiento, validación y prueba.
- Calcular métricas por horizonte e instalación.
- Versionar datasets, variables, modelos y resultados.

### Criterio de cierre

Existe una comparación reproducible y el modelo seleccionado mejora o justifica su uso frente a la línea base.

## 17. Implementar alertas y notificaciones

Estado: implementación inicial integrada con las tablas existentes `alertas` y `notificaciones`. Un cálculo guardado crea incidentes por consumo inusual, posible fuga, nivel bajo y, con configuración y última señal disponibles, pérdida de comunicación. Las notificaciones web se asignan a miembros activos; hay prioridad, deduplicación diaria y atención abierta → reconocida → resuelta/descartada con auditoría. Pendiente validar en MySQL aislado y con operación real; no existe ejecución automática ni aviso push/correo. Ver [implementación y límites](docs/ANALITICA_IMPLEMENTACION.md).

### Actividades

- Generar alertas por consumo inusual, posible fuga, nivel bajo y pérdida de comunicación.
- Definir prioridad, deduplicación y ciclo de atención.
- Implementar primero notificaciones dentro de la web y el aplicativo.
- Registrar reconocimiento, resolución o descarte.

### Criterio de cierre

Las alertas llegan a usuarios autorizados, no se duplican innecesariamente y conservan su historial de atención.

## 18. Implementar el motor tarifario

Estado: motor determinista con decimales, tramos marginales, cargo fijo, conceptos adicionales, impuesto explícito y redondeo probado con casos manuales. Una ruta autenticada resuelve una tarifa versionada del catálogo por proveedor, categoría y vigencia completa del ciclo, y conserva el cálculo estimado en `costos_estimados`. No hay precios reales cargados ni conexión automática del pronóstico al ciclo; los volúmenes son declarados y quedan etiquetados. Ver [implementación, supuestos y límites](docs/TARIFAS_IMPLEMENTACION.md).

### Actividades

- Versionar tarifas por empresa, categoría y vigencia.
- Convertir litros a metros cúbicos.
- Aplicar tramos, cargos fijos y conceptos documentados.
- Conservar las fuentes y los supuestos empleados.

```text
Machine Learning → predicción de volumen → motor tarifario → costo estimado
```

### Criterio de cierre

Los cálculos coinciden con casos manuales de prueba y el modelo de Machine Learning no predice dinero directamente.

## 19. Integrar el prototipo físico

### Actividades

- Seleccionar y conectar el ESP32 y los sensores.
- Documentar la calibración de cada sensor.
- Publicar telemetría mediante MQTT.
- Manejar desconexiones, reloj inválido y reintentos.
- Comparar las lecturas con mediciones de referencia.

### Criterio de cierre

El flujo ESP32–MQTT–backend–MySQL funciona de extremo a extremo con mediciones trazables.

## 20. Implementar el control seguro de actuadores

### Actividades

- Implementar modos manual y automático.
- Definir niveles mínimos y máximos.
- Limitar el tiempo máximo de funcionamiento.
- Incorporar interbloqueos, expiración de órdenes y estado seguro.
- Registrar y confirmar cada acción.

### Criterio de cierre

Las bombas y válvulas solo responden a órdenes autorizadas y pasan a un estado seguro ante errores o pérdida de comunicación.

## 21. Ejecutar pruebas integrales

### Actividades

- Ejecutar pruebas unitarias, de integración, API y base de datos.
- Probar permisos, aislamiento entre organizaciones y auditoría.
- Probar el flujo ESP32–MQTT–API–MySQL.
- Probar la página web y el aplicativo móvil.
- Simular fallos de red, duplicados y sensores defectuosos.

### Criterio de cierre

Todas las funciones críticas superan pruebas documentadas y los defectos bloqueantes están resueltos.

## 22. Preparar el despliegue y la operación

### Actividades

- Separar ambientes de desarrollo, pruebas y producción.
- Crear un procedimiento reproducible de despliegue.
- Proteger comunicaciones con HTTPS y gestionar secretos fuera del código.
- Configurar copias de seguridad, monitoreo y registros.
- Documentar recuperación ante fallos.

### Criterio de cierre

El sistema puede desplegarse, actualizarse, supervisarse y recuperarse mediante procedimientos documentados.

## 23. Realizar una prueba piloto

### Actividades

- Seleccionar una instalación controlada.
- Definir el periodo y protocolo de recopilación.
- Comparar lecturas con instrumentos o mediciones de referencia.
- Recoger retroalimentación de los diferentes tipos de usuario.
- Documentar incidencias y limitaciones observadas.

### Criterio de cierre

Informe del piloto con datos trazables, resultados reales, limitaciones y acciones de mejora.

## 24. Completar la validación académica

### Actividades

- Refinar la pregunta de investigación.
- Definir población, muestra, variables e indicadores.
- Documentar metodología y experimentos reproducibles.
- Reportar métricas obtenidas sin exagerar los resultados.
- Diferenciar simulación, prueba técnica y validación real.

### Criterio de cierre

Resultados académicos sustentados por evidencia reproducible y coherentes con los datos disponibles.

## 25. Cerrar la documentación y entrega

### Actividades

- Finalizar el manual técnico, de instalación y de usuario.
- Actualizar diagramas y diccionario de datos.
- Documentar la API, los tópicos MQTT y los formatos de mensajes.
- Versionar código, scripts, pruebas y datasets.
- Preparar una demostración funcional de extremo a extremo.

### Criterio de cierre

El repositorio contiene todos los elementos necesarios para instalar, probar, demostrar y mantener el sistema.

## Flujo de demostración final

```text
Sensor o simulador
    → MQTT/HTTP
    → validación en FastAPI
    → almacenamiento en MySQL
    → agregación y análisis
    → predicción o anomalía
    → alerta
    → visualización web y móvil
```

## Próximo paso recomendado

Continuar con el **hito 10: ingesta de mediciones**, primero HTTP y después MQTT. Mantener explícita la separación entre datos simulados y reales, sin confundir la API implementada con interfaces web/Android terminadas.


## Checkpoint de ejecucion integral - 2026-10-09

Estado: avance local comprobado; piloto no aceptado.

- Se consolido `docs/MATRIZ_CAPACIDADES.md` con 22 capacidades y pesos fijos (100 puntos), trazabilidad a secciones del plan, fases, archivos, criterios y evidencia. `docs/EJECUCION_LUNA.md` registra comandos/resultados y `docs/BLOQUEOS_Y_DECISIONES.md` documenta dependencias externas.
- Web ES/EN, tema claro/oscuro, overview integrado y pruebas de accesibilidad seleccionadas quedaron verificadas en Chrome. Prediccion y bandas mantienen el aviso de incertidumbre no calibrada.
- Cliente Android API/SecureStore pasa 17/17 pruebas Node. Gradle `assembleRelease` genero APK universal autocontenido; firma debug y alineacion pasan, SHA-256 `2DFB10C32D008BB54D4A11AE77628C2980710DD628A22C82A1905F576F6191DB`. Sin dispositivo conectado, no hay aceptacion Android.
- Pipeline predictivo causal y backtest sintetico versionados; no se usan sus metricas como validacion de campo. Falta telemetria real calibrada.
- Pendientes P0: resolver fuente autoritativa de planes/derechos, probar roles y migraciones en PostgreSQL nativo aislado, completar integracion fisica HidroSense/actuadores y ejecutar instalacion de solo lectura con protocolo de campo. No se despliega ni se asigna un porcentaje de aceptacion parcial.
