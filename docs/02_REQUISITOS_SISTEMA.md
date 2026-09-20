# Hito 2 — Requisitos del sistema

Versión 0.1 · 19 de septiembre de 2026.

Fuente: [alcance del MVP](01_ALCANCE_MVP.md). Pilotos: casa y universidad. Equipo: dos personas, un mes. Clientes: web responsiva y Android, con API común.

Estado: especificación elaborada para revisión. Todos los requisitos están **planificados**. Los criterios siguientes son pruebas exigidas, no resultados obtenidos. La propuesta serial + código de activación sigue pendiente de confirmación; puede avanzarse con los requisitos independientes.

## 1. Convenciones y prioridades

- **P0:** núcleo necesario para aceptar el MVP.
- **P1:** extensión que se intentará completar tras estabilizar el núcleo; decisión al cerrar la tercera semana.
- **RF:** requisito funcional; **RNF:** requisito de calidad; **HU:** historia de usuario; **CA:** criterio de aceptación.
- Cada requisito deberá vincularse a su implementación y evidencia de prueba antes de marcarse validado.
- Administrador significa administrador de una organización, no de toda la plataforma.

## 2. Requisitos funcionales P0

| ID | Requisito | Plataforma o componente | Criterio de aceptación |
| --- | --- | --- | --- |
| RF-01 | Permitir registro autónomo con nombre, correo y contraseña; mantener correo único normalizado. | Web, Android, API | CA-01: registro válido crea una cuenta; campos inválidos y correo duplicado no crean una segunda cuenta. |
| RF-02 | Permitir inicio y cierre de sesión; rechazar cuentas desactivadas y sesiones vencidas o revocadas. | Ambos clientes, API | CA-02: credenciales válidas permiten entrar; tras cerrar sesión, la credencial de esa sesión no permite una nueva operación protegida. |
| RF-03 | Permitir consultar y actualizar el nombre y cambiar la contraseña verificando la actual; revocar sesiones al cambiarla. | Ambos clientes, API | CA-03: otro usuario no puede editar el perfil; contraseña incorrecta impide el cambio. Recuperación por correo queda pendiente de definición. |
| RF-04 | Permitir crear organización e instalación durante la incorporación; asignar al creador como administrador y permitir seleccionar organizaciones autorizadas. | Ambos clientes, API | CA-04: el creador obtiene membresía de su organización; cambiar un identificador no concede acceso a otra. |
| RF-05 | Gestionar invitaciones de un solo uso dirigidas a un usuario, con rol, caducidad y posibilidad de revocación. | Administración web; aceptación en ambos | CA-05: solo el destinatario autenticado puede aceptar; aceptación no requiere reclamar la serial otra vez; invitación vencida o revocada se rechaza. |
| RF-06 | Permitir al administrador cambiar roles o desactivar membresías; mantener al menos un administrador activo por organización. | Web, API | CA-06: la API aplica el nuevo permiso en la siguiente petición; impide eliminar al último administrador, incluso ante cambios concurrentes. |
| RF-07 | Provisionar equipos y vincularlos mediante serial y prueba de posesión de un solo uso, en una transacción. | Herramienta interna; vinculación en ambos | CA-07: serial desconocida, código inválido/usado/vencido o equipo reclamado se rechazan sin revelar datos de su propietario; dos reclamaciones concurrentes producen un solo propietario. Propuesta pendiente de confirmación. |
| RF-08 | Mostrar a una cuenta sin recursos una pantalla de incorporación; restringir sus operaciones a cuenta, creación de organización, vinculación e invitaciones. | Ambos clientes | CA-08: no aparecen mediciones ajenas ni datos simulados presentados como propios; una invitación válida habilita los recursos autorizados. |
| RF-09 | Gestionar instalaciones, reservorios, puntos, dispositivos, sensores y calibraciones con bajas lógicas y validación de relaciones. | Web, API | CA-09: rechazar capacidad no positiva y asociaciones entre instalaciones diferentes; desactivar no elimina lecturas históricas. |
| RF-10 | Recibir telemetría autenticada mediante HTTP y posteriormente MQTT, conservando mensaje original sin secretos. | ESP32, API, broker | CA-10: un equipo autorizado envía lecturas de sus sensores; otro equipo no puede suplantarlo ni publicar en su ámbito. |
| RF-11 | Validar versión de mensaje, unidades, magnitud/tipo de sensor, tiempos, rangos, calidad y calibración; deduplicar por dispositivo, arranque y secuencia. | Ingesta | CA-11: reenviar diez veces el mismo mensaje almacena un conjunto de mediciones; datos inválidos se rechazan o marcan según contrato, con motivo trazable. |
| RF-12 | Registrar última comunicación y detectar desconexión según cadencia configurada; manejar reintentos y cambios de arranque. | ESP32, backend | CA-12: una interrupción controlada cambia el estado y genera un episodio; al reconectar se actualiza el estado sin duplicar mensajes reenviados. |
| RF-13 | Generar simulación reproducible y preservar origen real/simulado en ingesta, agregación, análisis y visualización. | Simulador, backend, ambos clientes | CA-13: misma semilla y configuración reproducen los datos; cada pantalla y exportación identifica el origen; resultados separados por origen. |
| RF-14 | Calcular consumo horario y diario con cobertura, calidad, método y versión; tratar reinicios del contador y evitar doble conteo hidráulico. | Backend analítico | CA-14: un dataset conocido produce los volúmenes esperados; periodos sin lectura no se convierten automáticamente en consumo cero. |
| RF-15 | Mostrar consumo, nivel/porcentaje, última actualización y estado de equipo para la instalación seleccionada. | Web, Android | CA-15: ambas interfaces coinciden para la misma consulta; muestran sin datos, desactualizado y error explícitamente. El porcentaje requiere capacidad/geometría calibradas. |
| RF-16 | Consultar históricos con intervalo, instalación y origen; comparar periodos o instalaciones autorizadas. | Web, Android para históricos; comparación avanzada en web | CA-16: filtros y unidades coinciden con la respuesta API; intervalos vacíos y periodos incompletos se identifican. |
| RF-17 | Detectar consumo inusual, flujo continuo compatible con posible fuga, nivel bajo y falta de comunicación, usando reglas configuradas y versionadas. | Backend | CA-17: escenarios normales y anómalos tienen resultados esperados documentados; cada evento conserva evidencia, umbral y duración. |
| RF-18 | Gestionar alertas por episodio: abierta, reconocida, resuelta o descartada; registrar quién cambió su estado y cuándo. | Ambos clientes, API | CA-18: operador o administrador atiende una alerta; lector y analista no la modifican; repeticiones del episodio no generan avisos ilimitados. |
| RF-19 | Comparar una línea base y un modelo sencillo con particiones temporales y generar previsión horaria de las siguientes 24 horas cuando haya datos suficientes. | Analítica; consulta en ambos clientes | CA-19: se documentan MAE, particiones, variables y origen; interfaz señala historial insuficiente; baseline se conserva si el modelo no mejora. |
| RF-20 | Exportar consumo y alertas en CSV según permisos y filtros. | Web, API | CA-20: filas, unidades, fechas, zona horaria y origen coinciden con la consulta; exportación no incluye datos de otra organización ni secretos. |
| RF-21 | Auditar cambios sensibles: membresías, vinculación, configuración, atención de alertas y acciones de control si se habilitan. | Backend | CA-21: cada acción contiene actor, organización, fecha y referencia; no registra contraseñas, tokens ni códigos de activación. |

Las invitaciones pueden compartirse mediante enlace desde el administrador durante el piloto; no se presupone un servicio de correo implementado. El mecanismo debe verificar el destinatario sin basarse únicamente en que alguien conoce su correo; su definición se cierra antes de implementar RF-05.

## 3. Extensiones P1

| ID | Requisito | Criterio de aceptación |
| --- | --- | --- |
| RF-22 | Estimar costos mediante volumen medido y pronosticado más motor tarifario versionado. | CA-22: casos manuales coinciden con tramos, vigencia, cargos y redondeo; fuente real o tarifa ficticia identificada; nunca se presenta como recibo oficial. |
| RF-23 | Emitir recomendaciones basadas en reglas y evidencia. | CA-23: cada recomendación identifica su motivo; no promete ahorro ni confirma fugas sin comprobación. |
| RF-24 | Enviar notificaciones push a Android. | CA-24: probar recepción con aplicación en segundo plano y permiso concedido; entrega fallida queda registrada; contenido no expone información privada en pantalla bloqueada por defecto. |
| RF-25 | Controlar bomba o válvula en banco de pruebas, manualmente o mediante niveles. | CA-25: probar permisos, caducidad, límites de tiempo/nivel, sensor defectuoso, parada local y pérdida de comunicación; auditar orden y confirmación, distinguiendo señal lógica y estado físico. |

RF-25 solo se incorpora después de aprobar las pruebas del monitoreo. No incluye control predictivo por ML en instalaciones reales. Datos simulados no deben activar equipos físicos.

## 4. Matriz de permisos propuesta

Los permisos se aplican dentro de la organización de la membresía activa. Se deniega cualquier operación no permitida explícitamente. El frontend refleja permisos, pero la API los verifica en cada petición. La membresía permite acceso a todas las instalaciones de esa organización en este MVP.

| Operación | Administrador | Operador | Analista | Lector |
| --- | --- | --- | --- | --- |
| Consultar dashboard, históricos, predicciones y alertas | Sí | Sí | Sí | Sí |
| Comparar instalaciones autorizadas | Sí | Sí | Sí | Sí |
| Exportar CSV | Sí | No | Sí | No |
| Reconocer, resolver o descartar alertas | Sí | Sí | No | No |
| Gestionar miembros e invitaciones | Sí | No | No | No |
| Crear/editar instalaciones, reservorios y puntos | Sí | No | No | No |
| Vincular y desactivar dispositivos | Sí | No | No | No |
| Cambiar calibraciones y umbrales | Sí | No | No | No |
| Consultar auditoría de la organización | Sí | No | No | No |
| Configurar tarifas, si se incorpora RF-22 | Sí | No | No | No |
| Ordenar control manual, si se incorpora RF-25 | Sí | Sí | No | No |
| Habilitar modo automático y límites de control | Sí | No | No | No |
| Provisionar equipos o acceder a otra organización | No | No | No | No |

Cada persona gestiona solo su cuenta. El provisionamiento pertenece a un procedimiento técnico interno separado de los roles de cliente. Los modelos se entrenan mediante un proceso técnico durante el piloto; ningún rol adquiere por ello acceso al dataset de otras organizaciones.

## 5. Requisitos no funcionales

| ID | Requisito y objetivo propuesto | Verificación |
| --- | --- | --- |
| RNF-01 | Aislamiento entre organizaciones y mínimo privilegio en consultas, exportaciones, mensajes y cambios. | Probar dos organizaciones, cuatro roles e identificadores alterados; ningún acceso indebido en la batería de pruebas. |
| RNF-02 | Contraseñas con hash adecuado, secretos fuera del repositorio y comunicaciones autenticadas/cifradas en el despliegue piloto. Tokens y activaciones no deben quedar en logs. | Revisar configuración y secretos; probar accesos sin credencial, vencidos y revocados. Parámetros concretos en arquitectura. |
| RNF-03 | Limitar intentos de login y activación con valores configurables; impedir reclamación concurrente y reutilización. | Prueba de exceso de intentos con el límite configurado y dos solicitudes concurrentes; recuperar acceso mediante procedimiento documentado. |
| RNF-04 | Latencia de visualización: percentil 95 ≤ 15 segundos desde recepción en servidor durante 30 minutos con red estable. | Medir timestamps de recepción y presentación en ambos clientes; registrar cadencia y condiciones del ensayo. Es objetivo, no resultado. |
| RNF-05 | Perfil mínimo de carga propuesto: dos dispositivos, publicación cada 10 segundos y cuatro usuarios simultáneos durante el ensayo. | Medir errores y latencia bajo ese perfil; sin pérdidas de mensajes confirmados como aceptados. Ajustar si cambia hardware/cadencia. |
| RNF-06 | Mantener integridad referencial, deduplicación y coherencia de operaciones atómicas. | Inserciones inválidas, reintentos y concurrencia; verificar rollback de transacciones fallidas. |
| RNF-07 | Guardar tiempos en UTC y mostrar calendario de la instalación, inicialmente America/Lima; unidades explícitas. | Casos alrededor de medianoche local, orden temporal y conversión litros/m³; no confiar en la zona del navegador. |
| RNF-08 | Conservar datos ante errores de red y mostrar estado desactualizado; no afirmar disponibilidad continua sin evidencia. | Cortar red, restaurar y verificar historial y reintentos. Capacidad de cola del ESP32 y política de descarte se fijan con hardware. |
| RNF-09 | Web usable en dos navegadores de escritorio y ancho de 360 píxeles; APK probado en al menos un Android físico. | Registro, vinculación, dashboard y alertas completados en cada superficie; versión mínima Android pendiente del dispositivo objetivo. |
| RNF-10 | Formularios con etiquetas, errores comprensibles y navegación por teclado en web; origen/calidad no indicados solo por color. | Recorrido manual con teclado y revisión de estados vacío, carga, fallo y sin conexión. |
| RNF-11 | Resultados analíticos reproducibles y ausencia de información futura en entrenamiento/features de cada partición. | Guardar semilla, versiones, dataset, fechas de corte, configuración y métricas; probar ventanas y rezagos sin fuga temporal. |
| RNF-12 | Instalación, configuración y migraciones versionadas, con pruebas de operaciones críticas. | Ejecutar instrucciones en entorno limpio; identificar versión de esquema y ejecutar pruebas. |
| RNF-13 | Copia previa a migraciones y copia diaria durante el piloto; recuperación documentada. | Restaurar una copia de prueba y verificar conteos/relaciones. Objetivos iniciales: pérdida máxima de 24 horas y recuperación en 4 horas, sujetos al ensayo. |
| RNF-14 | Minimizar datos personales y proteger exportaciones; no recopilar datos de pacientes ni alumnos para medir consumo. | Revisar campos y CSV; neutralizar fórmulas en texto exportado; política de retención y eliminación pendiente antes del piloto con usuarios reales. |

## 6. Historias de usuario y casos de uso

Las historias agrupan los requisitos anteriores. Sus criterios CA son la referencia de aceptación; no se duplican como pruebas distintas.

| Historia / caso | Como… quiero… para… | Requisitos | Escenario principal y alternativa |
| --- | --- | --- | --- |
| HU-01 / CU-01 | Persona nueva, crear una cuenta para acceder desde web y Android. | RF-01–04, RF-08 | Registro → sesión → incorporación; correo duplicado o credenciales inválidas muestran error sin crear recursos adicionales. |
| HU-02 / CU-02 | Propietario, vincular mi equipo para ver sus mediciones. | RF-07–08, RF-21 | Crear organización/instalación → serial y activación → dispositivo disponible en ambos clientes; fallo no cambia propietario. |
| HU-03 / CU-03 | Administrador, invitar personas con distintos roles para compartir la instalación. | RF-05–06 | Crear invitación → destinatario acepta → acceso según rol; invitación revocada no crea membresía. |
| HU-04 / CU-04 | Administrador, registrar infraestructura para contextualizar las lecturas. | RF-09 | Crear reservorio/punto/sensor → calibración; referencia ajena o dato físico inválido se rechaza. |
| HU-05 / CU-05 | Operador, recibir datos confiables para supervisar la instalación. | RF-10–15 | Lectura → ingesta → validación → agregado → pantalla; duplicado no suma consumo y desconexión queda visible. |
| HU-06 / CU-06 | Usuario autorizado, consultar históricos para comprender el consumo. | RF-15–16 | Seleccionar instalación, periodo y origen → gráfica; periodo vacío no aparece como cero confirmado. |
| HU-07 / CU-07 | Operador, atender alertas para registrar el seguimiento de incidentes. | RF-17–18, RF-21 | Evento → alerta → reconocimiento → resolución/descartado; intento de lector se rechaza. |
| HU-08 / CU-08 | Analista, consultar pronósticos y exportar datos para evaluar patrones. | RF-19–20 | Modelo/baseline evaluado → pronóstico y CSV autorizado; sin historial suficiente se informa esa condición. |
| HU-09 / CU-09 | Equipo técnico, reproducir el piloto para demostrar sus resultados. | RF-10–14, RF-21; RNF-11–13 | Instalar → simular → comparar referencias → piloto → copia/restauración; documentar fallos y origen de cada resultado. |
| HU-10 / CU-10 | Usuario autorizado, ver costos y recomendaciones para planificar consumo. | RF-22–23 (P1) | Volumen → tarifa vigente → estimación explicada; tarifa ausente impide mostrar un costo inventado. |
| HU-11 / CU-11 | Usuario Android, recibir avisos para conocer incidentes fuera de la app. | RF-24 (P1) | Alerta → envío → recepción; permisos denegados conservan alerta dentro de la app. |
| HU-12 / CU-12 | Operador, accionar un actuador de pruebas para verificar respuesta segura. | RF-25 (P1) | Orden autorizada → interbloqueos → ejecución → confirmación; sin confirmación se muestra estado desconocido. |

## 7. Trazabilidad al alcance

| Objetivo del hito 1 | Requisitos principales |
| --- | --- |
| MVP-01 Cuenta y acceso | RF-01–06, RF-08; RNF-01–03 |
| MVP-02 Vinculación | RF-07–08, RF-21; RNF-03, RNF-06 |
| MVP-03 Gestión | RF-04–06, RF-09 |
| MVP-04 Telemetría | RF-10–12; RNF-04–08 |
| MVP-05 Datos | RF-13–14; RNF-06–07, RNF-11 |
| MVP-06 Web | RF-01–09, RF-15–20; RNF-09–10 |
| MVP-07 Android | RF-01–04, aceptación RF-05, RF-07–08, RF-15–19; RNF-09–10 |
| MVP-08 Anomalías | RF-17–18 |
| MVP-09 Forecasting | RF-19; RNF-11 |
| MVP-10 Reportes | RF-16, RF-20 |
| MVP-11 Piloto y entrega | HU-09; RNF-04–14 y criterios de piloto del hito 1 |
| Extensiones | RF-22–25 |

## 8. Decisiones pendientes e impacto

| Decisión | Propuesta o información necesaria | Cuándo resolver |
| --- | --- | --- |
| Vinculación y acceso compartido | Serial + activación; invitado accede sin reclamar equipo. | Antes de implementar RF-07. |
| Dedicación y fecha de inicio | Horas disponibles por persona y fecha de entrega. | Antes de comprometer calendario detallado. |
| Hardware y sitio universitario | Presupuesto, tuberías, reservorio, Wi-Fi, permisos y referencia de calibración. | Antes de comprar o instalar. |
| Verificación de identidad y recuperación | Definir verificación de correo o alternativa confiable para invitaciones y recuperación de cuenta; no enviar contraseñas. | Antes de RF-05 y del piloto con usuarios. |
| Android objetivo y alojamiento | Teléfono/versión Android, servidor y acceso a red. | Hito 3. |
| Parámetros de operación | Cadencia, umbrales, tolerancia de sensores, cola offline y mínimo historial predictivo. | Contrato IoT y preparación de pruebas. |
| Retención de información | Duración del piloto, conservación y eliminación de cuentas/datos. | Antes de recopilar datos personales reales. |

## 9. Dependencias del esquema y siguiente hito

El SQL inicial todavía no modela todos los flujos de registro, sesión revocable, invitación, activación y equipo sin instalación. Tampoco basta el estado actual de una alerta para registrar su responsable e historial de transiciones. Estos requisitos deben traducirse a un diseño concreto y luego a migraciones; no se considera que estén implementados por existir tablas relacionadas.

Las decisiones de roles e instalaciones mantienen el alcance por organización del hito 1. Si la universidad exige permisos por instalación, habrá que revisar membresías y autorización antes de desarrollar los endpoints afectados.

Cierre documental: requisitos funcionales/no funcionales, matriz, historias, casos, criterios y trazabilidad elaborados. Aprobación de las decisiones pendientes aún no registrada. Siguiente entregable: hito 3, arquitectura técnica de web, Android, backend, IoT y procesamiento analítico.
