# Hito 1 — Alcance del MVP

Versión: 0.1 · Fecha: 19 de septiembre de 2026.

Estado: propuesta documentada a partir de las decisiones del usuario; pendiente de confirmar la interpretación de vinculación por serial y aprobar el alcance. Las funcionalidades descritas están planificadas, no implementadas ni validadas.

## 1. Decisiones confirmadas

- Pilotos en la casa del usuario y en su universidad.
- Equipo de dos personas y plazo de un mes.
- Posibilidad de conseguir hardware; modelos, presupuesto y disponibilidad todavía sin definir.
- Página web responsiva y aplicativo para Android, con backend común.
- Registro autónomo de usuarios y vinculación de dispositivos por serial.
- Buscar un alcance mayor que el monitoreo básico, conservando pruebas y calidad.

## 2. Objetivo y límites del piloto

Entregar un prototipo reproducible que permita registrarse, vincular un dispositivo propio, recibir mediciones de consumo y nivel, consultarlas en web y Android, detectar posibles anomalías y mostrar pronósticos iniciales.

Se proponen dos organizaciones independientes: hogar y universidad, cada una con una instalación piloto. El sistema admitirá otros tipos de establecimientos mediante su clasificación, pero este mes solo se evaluarán los dos escenarios indicados. El usuario podrá pertenecer a ambas organizaciones sin compartir sus datos con miembros no autorizados.

La prueba universitaria se limita inicialmente a un punto autorizado o banco de pruebas; no se presupone acceso a la red de agua ni a los sistemas de toda la universidad. El permiso y el punto físico están pendientes. Una demostración en banco debe reportarse como tal.

El mes se cuenta desde el inicio acordado del desarrollo; no se fija una fecha final sin conocer ese inicio y la dedicación diaria. La planificación semanal es una estimación, no una garantía.

## 3. Registro y vinculación por serial

Interpretación propuesta de la solicitud: el usuario puede crear su cuenta desde web o Android; para consultar mediciones propias necesita vincular un dispositivo o recibir una invitación a una organización que ya tenga dispositivos vinculados.

1. El usuario se registra e inicia sesión.
2. Sin dispositivos ni invitaciones, accede a su cuenta y a la pantalla de vinculación; no ve mediciones de otras personas.
3. Puede crear su organización e instalación y queda como administrador de esa organización.
4. Introduce la serial de un dispositivo previamente provisionado por el equipo del proyecto y un código de activación de un solo uso, entregado con el dispositivo.
5. El backend comprueba la identidad, la prueba de posesión y que el dispositivo esté disponible. Registra la vinculación de forma atómica y auditada.
6. El dispositivo aparece en ambas plataformas al entrar con la misma cuenta; no requiere vincularse dos veces.
7. El administrador invita a otros usuarios y les asigna un rol. Los invitados no deben reclamar otra vez el dispositivo.

La serial identifica el dispositivo y no constituye por sí sola una contraseña. El código de activación se almacena protegido, tiene caducidad y límite de intentos. No se expone la credencial usada por el ESP32 para transmitir.

Un dispositivo pertenece a una sola instalación a la vez. Una serial reclamada no puede apropiarse desde otra cuenta. En el MVP no habrá transferencia autónoma: desvinculación o cambio de propietario requerirá un procedimiento administrativo que conserve el historial y evite acceso del nuevo propietario a datos anteriores.

Decisión pendiente: confirmar si esta interpretación coincide con la restricción de acceso solicitada.

## 4. Actores y permisos propuestos

| Actor | Alcance inicial |
| --- | --- |
| Usuario registrado sin instalación | Gestiona su cuenta, vincula un equipo propio o acepta invitación. |
| Administrador de organización | Gestiona miembros, instalaciones, dispositivos y configuración de su organización. |
| Operador | Supervisa dispositivos y atiende alertas; control físico solo si se habilita la extensión correspondiente. |
| Analista | Consulta históricos, resultados analíticos y exportaciones autorizadas. |
| Lector | Consulta indicadores y alertas de su organización. |
| Equipo técnico del proyecto | Provisiona equipos mediante un procedimiento interno; no obtiene acceso global por registrarse como administrador. |

Para el MVP los permisos se asignan por organización. Permisos particulares por instalación dentro de una misma organización quedan para una fase posterior, salvo que los requisitos universitarios los hagan obligatorios. Esta decisión debe reflejarse en el hito 2.

## 5. Funciones comprometidas en la propuesta

| ID | Función | Entregable verificable |
| --- | --- | --- |
| MVP-01 | Cuenta y acceso | Registro, inicio/cierre de sesión y autorización por organización y rol. |
| MVP-02 | Vinculación | Serial y código de activación; rechazo de códigos inválidos y reclamaciones duplicadas. |
| MVP-03 | Gestión | Organizaciones, miembros, instalaciones, reservorios, sensores y dispositivos. |
| MVP-04 | Telemetría | Ingesta HTTP inicial y MQTT posterior con ESP32, validación, deduplicación y estado de conexión. |
| MVP-05 | Datos | Origen real/simulado visible, timestamps UTC y agregaciones horarias/diarias con calidad y cobertura. |
| MVP-06 | Web | Dashboard responsivo, configuración, históricos, filtros y atención de alertas. |
| MVP-07 | Android | APK instalable con registro, vinculación, selección de instalación, dashboard, históricos y alertas. |
| MVP-08 | Anomalías | Reglas documentadas para consumo inusual, flujo continuo, nivel bajo y pérdida de comunicación. |
| MVP-09 | Forecasting | Comparación temporal de una línea base y un modelo sencillo; pronóstico horario con horizonte propuesto de 24 horas. |
| MVP-10 | Reportes | Exportación CSV de consumo y alertas según permisos; comparación de periodos o instalaciones autorizadas. |
| MVP-11 | Piloto y entrega | Pruebas en casa y universidad, manual breve y demostración reproducible. |

La web concentra administración avanzada. Android incluye los flujos operativos anteriores; no se exige duplicar todas las pantallas administrativas durante este mes. Alertas dentro de las aplicaciones no equivalen a notificaciones push con la aplicación cerrada.

Si aún no existe historial suficiente, el pronóstico muestra esa condición. La demostración con datos simulados será identificada y no demostrará precisión real. Si el modelo no mejora la línea base, se conserva la línea base y se documenta el resultado.

## 6. Alcance ampliado que se intentará alcanzar

| Prioridad | Extensión | Condición de inclusión |
| --- | --- | --- |
| 1 | Estimación de costos | Motor tarifario básico separado del ML; tarifa documentada o ficticia explícita, con casos de cálculo comprobados. |
| 2 | Recomendaciones explicables | Mensajes basados en reglas y evidencia, sin prometer ahorro. |
| 3 | Push en Android | Configuración del canal y prueba de entrega; mantener alertas internas si no se integra a tiempo. |
| 4 | Bomba o válvula en banco de pruebas | Solo tras estabilizar monitoreo: control manual y automático por niveles, permisos, límites de tiempo, parada local y confirmación de estado. |

Estas extensiones son objetivos adicionales del mes, no condiciones garantizadas de entrega. Al finalizar la tercera semana se determina cuáles pueden completarse y probarse sin comprometer el núcleo. Cualquier extensión incompleta se documenta como pendiente y no se presenta como terminada.

## 7. Fuera del alcance del mes

- Aplicativo para iOS y publicación obligatoria en tiendas.
- Control predictivo autónomo mediante ML en instalaciones reales.
- Facturación oficial, pagos y soporte de todas las empresas proveedoras.
- Redes neuronales complejas, clustering productivo y reentrenamiento automático.
- WhatsApp, SMS e integración con sistemas administrativos universitarios.
- Certificación industrial, despliegue masivo y garantías de ahorro o precisión.

## 8. Hardware por definir

Se requiere capacidad de medir caudal y nivel con ESP32 en cada escenario, conectividad y una forma de contrastar las lecturas con una referencia. Se evaluará disponer de un kit por sitio para recopilar datos simultáneamente. Si se usa un único kit trasladado, las campañas se documentarán por separado.

Antes de recomendar compras se necesitan dimensiones y geometría del reservorio, diámetro de tubería, condiciones de agua/presión, disponibilidad de Wi-Fi, presupuesto y permiso de instalación. No se han elegido modelos ni se afirma que exista hardware instalado. Los actuadores son opcionales para la extensión de banco de pruebas.

## 9. Plan de cuatro semanas para dos personas

| Semana | Persona A: backend, datos e IoT | Persona B: web y Android | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Requisitos, revisión del esquema, contrato API, autenticación y diseño de activación | Flujos de usuario, prototipos y estructura de ambos clientes | Registro y contrato común; decisiones de hardware y autorización del piloto. |
| 2 | Vinculación, simulador trazable, ingesta HTTP, agregaciones y después MQTT | Vinculación y dashboards conectados a la API | Flujo completo con simulación; iniciar adquisición real tras pruebas básicas. |
| 3 | Reglas, forecasting inicial y calibración/integración física | Históricos, alertas, CSV y APK | Núcleo integrado; decidir extensiones viables. |
| 4 | Pruebas de integridad, evaluación y recuperación | Pruebas en dispositivos, correcciones y manuales | Pilotos, evidencias, entrega y limitaciones documentadas. |

Ambas personas revisan integración y seguridad. Las tareas pueden avanzar en paralelo una vez definidos sus contratos; la tabla organiza trabajo humano y no implica funcionalidades existentes. Preservar la última semana para pruebas y correcciones.

## 10. Criterios medibles de aceptación

Estos son objetivos propuestos, pendientes de comprobar:

1. Completar en web y Android el recorrido registro → vinculación → recepción de datos → visualización.
2. Una cuenta sin recursos vinculados o compartidos no obtiene mediciones privadas.
3. Probar dos organizaciones y los cuatro roles; ningún caso de acceso cruzado del conjunto de pruebas debe permitir datos u operaciones ajenas.
4. Ante dos intentos simultáneos de reclamar la misma serial, solo uno se completa; código usado, inválido o vencido se rechaza.
5. Reenviar diez veces un mismo mensaje genera un único mensaje almacenado y un único conjunto de mediciones.
6. En una prueba controlada de 30 minutos con red estable, el 95% de las lecturas aceptadas aparece en las interfaces en un máximo de 15 segundos desde su recepción en el servidor. Medir cadencia y latencia por separado.
7. Contrastar caudal/volumen y nivel con al menos cinco mediciones de referencia por kit; reportar error y repetibilidad. La tolerancia aceptable se definirá antes del ensayo según sensores y condiciones.
8. Comprobar agregaciones con un dataset de resultado conocido y evitar mezclar origen real y simulado.
9. Ejecutar escenarios normal, flujo continuo, nivel bajo y desconexión; registrar alertas esperadas, falsos positivos y resolución.
10. Comparar baseline y modelo con particiones temporales, MAE y origen del dataset documentados; sin fijar una precisión ficticia.
11. Probar el APK en al menos un teléfono Android físico y la web en dos navegadores de escritorio y un tamaño móvil.
12. Realizar una sesión documentada en casa y otra en universidad, indicando si cada una usa instalación real, banco de pruebas o simulación. Una sesión simulada no satisface una validación física pendiente.
13. Instalar desde instrucciones en un entorno limpio y comprobar copia y restauración de datos de prueba.

El hito 1 define estos criterios; no certifica que se hayan cumplido. Tolerancia de sensores, dedicación diaria y permisos del sitio deben cerrarse antes de aceptar el piloto completo.

## 11. Impacto en el diseño actual

El campo `dispositivos_iot.uid` puede representar la serial pública. El esquema actual exige instalación al registrar el dispositivo y no incluye el ciclo de activación de equipos sin dueño. En los hitos 2 a 4 se deberá diseñar provisionamiento, códigos de activación, invitaciones y reclamación atómica mediante migraciones. No asumir que vincular consiste en actualizar una instalación a partir de una serial enviada por el cliente.

El README principal presenta un orden de desarrollo orientado primero a MQTT/hardware; el contexto maestro pide establecer antes base de datos, API y dataset. Esta propuesta conserva ese orden de dependencias y prepara hardware en paralelo. Este documento no modifica el SQL ni constituye una migración.

## 12. Cierre del hito

Entregable: este alcance, con actores, funciones, exclusiones y criterios de aceptación. Estado: elaborado y pendiente de aprobación, especialmente del flujo serial + activación y la distinción entre núcleo comprometido y extensiones. Después continúa el hito 2: requisitos y matriz detallada de permisos.
