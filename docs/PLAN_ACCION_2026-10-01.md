# Plan de acción — Yaku Insight / HidroSense

Fecha prevista de ejecución: **2026-10-01**  
Estado: **planificado; no ejecutar infraestructura ni cargar datos hasta autorización expresa**

## 1. Objetivo

Preparar el Sistema Hírico para una presentación realista y para su evolución
comercial, con:

- identidad de marca y producto coherentes;
- roles globales simples y verificables;
- autoservicio para clientes domésticos y organizaciones;
- administración central, auditoría y métricas;
- planes comerciales basados en equipos, historial y soporte;
- cuatro HidroSense virtuales con seis semanas de historia y telemetría continua;
- control seguro de una electroválvula en la entrada de cada reservorio;
- despliegue reversible, medible y con consumo controlado.

Este documento distingue decisiones aprobadas de propuestas pendientes. No se
considera autorización para desplegar, modificar Supabase/Railway o crear cuentas.

## 2. Identidad de empresa y producto

### Decisiones aprobadas

- **Yaku Insight** es la empresa y la plataforma digital.
- **HidroSense** es el primer producto físico de Yaku Insight.
- HidroSense integra ESP32, sensores, electroválvula, firmware, identidad de
  fábrica y acceso a la plataforma.
- El cliente compra el hardware a Yaku Insight. No se admitirá hardware genérico
  no provisionado como si fuera un HidroSense oficial.
- La instalación física no forma parte de los planes. Yaku Insight podrá ofrecerla
  por separado, sujeta a cotización y disponibilidad.
- Se publicará un manual para instaladores externos. La parte hidráulica podrá
  realizarla un plomero; alimentación y actuadores que involucren riesgo eléctrico
  requerirán personal calificado.

### Cambios documentales

Revisar README, arquitectura, requisitos, contratos, documentación IoT,
analítica, despliegue, web y futura aplicación móvil para sustituir expresiones
genéricas como "ESP32 del cliente" por la terminología correcta:

```text
Yaku Insight  -> empresa y plataforma
HidroSense    -> equipo físico comercial
Sede          -> ubicación lógica en la plataforma
Instalación  -> servicio físico de montaje, cuando el contexto sea comercial
```

En el modelo técnico existente se podrá conservar temporalmente el nombre de
tabla `instalaciones`, pero la interfaz debe mostrar "sede" o "ubicación" para
evitar confundirla con el servicio de montaje.

## 3. Modelo de cuentas y autorización

### Jerarquía aprobada

Los roles pertenecen directamente a la cuenta; no existirá una jerarquía de
roles por membresía organizacional.

```text
Rol de plataforma
├── superadministrador
├── administrador
└── usuario
    ├── doméstico
    └── organización
```

- Una cuenta de tipo organización representa una sola organización.
- Una organización tiene una sola cuenta propietaria en esta primera versión.
- Una cuenta doméstica pertenece solamente a su hogar.
- No mezclar una cuenta de organización con el uso individual de un hogar.

### Superadministrador

Acceso total a la plataforma:

- crear y administrar cuentas con rol administrador;
- crear, bloquear, reactivar y desactivar cuentas;
- crear, desactivar y purgar organizaciones;
- gestionar planes, derechos y configuración global;
- provisionar y revocar seriales HidroSense y activaciones;
- consultar métricas, salud, errores y auditoría global;
- acceder a cualquier cliente para soporte o auditoría sin solicitar permiso.

El acceso global no generará una solicitud de consentimiento. Toda lectura y
mutación privilegiada debe conservar una auditoría interna inalterable. La
auditoría silenciosa significa "sin aviso previo al cliente", no "sin registro".

### Administrador global

- gestionar todas las cuentas domésticas y organizaciones;
- prestar soporte y corregir configuraciones;
- gestionar vinculación, desvinculación, reasignación, nombre, ubicación y
  configuración de dispositivos ya provisionados;
- activar o desactivar monitoreo y control remoto sin consentimiento previo;
- enviar o revocar recuperaciones de cuenta y revocar sesiones.

No podrá:

- crear administradores globales;
- provisionar o eliminar seriales HidroSense;
- bloquear cuentas;
- eliminar organizaciones;
- consultar la auditoría global;
- modificar planes o configuración global.

### Usuario doméstico u organización

Dentro de sus propios recursos podrá:

- crear, editar y retirar reservorios;
- vincular y desvincular HidroSense previamente provisionados;
- configurar sensores, umbrales y reservorios;
- visualizar mediciones, métricas, predicciones y alertas;
- reconocer y atender alertas;
- activar o desactivar monitoreo de sensores;
- activar o desactivar el control remoto de actuadores.

### Presentación del rol

El dashboard debe mostrar una etiqueta inequívoca:

- `Superadministrador del sistema`;
- `Administrador global`;
- `Usuario doméstico`;
- `Organización` o el nombre correspondiente.

### Cambios de datos requeridos

1. Agregar a usuarios un `rol_plataforma` con valores
   `superadministrador`, `administrador` y `usuario`.
2. Para `usuario`, agregar `tipo_cliente` con valores `domestico` y
   `organizacion`.
3. Definir una relación propietaria única entre cuenta y hogar/organización.
4. Migrar o retirar gradualmente el modelo actual de membresías y sus roles.
5. Implementar la nueva matriz de autorización antes de retirar las reglas
   actuales; nunca dejar un periodo sin control de acceso.
6. Agregar pruebas negativas de acceso cruzado para cada rol y tipo de cuenta.

## 4. Registro, configuración y recuperación

### Flujo aprobado

1. Registro público.
2. Selección de cuenta `Doméstico` u `Organización`.
3. Verificación de correo.
4. Configuración de perfil, sede, reservorios, capacidades y altura.
5. Aplicación del plan Base o selección de un plan pagado.
6. Vinculación de un HidroSense provisionado mediante serial y código secreto
   de activación de un solo uso.
7. Activación de mediciones, alertas y configuraciones.

No se exigirá aprobación manual general. El administrador revisará cuentas
bloqueadas, sospechosas o que soliciten soporte.

### Recuperación recomendada

- Los enlaces de recuperación son automáticos, aleatorios, de un solo uso,
  almacenados mediante hash y con expiración corta.
- Superadministrador y administrador pueden enviar un enlace nuevo, revocar
  enlaces pendientes, revocar sesiones y reactivar una cuenta según sus permisos.
- Ningún administrador puede leer el token ni la contraseña del usuario.
- No implementar contraseñas temporales asignadas por soporte.
- Las contraseñas suministradas durante la planificación no se copiarán al
  repositorio. Antes de ejecutar se generarán credenciales únicas y seguras, y
  se recomendará MFA obligatorio para el superadministrador.

### Eliminación aprobada

- Desactivación inmediata y reversible.
- Ventana de recuperación de 30 días.
- Purga definitiva posterior mediante trabajo controlado.
- Preservar sólo la auditoría mínima necesaria y documentar su retención.
- No ejecutar borrados físicos en cascada sin una previsualización exacta.

## 5. HidroSense: sensores y actuador

### Configuración aprobada para todos los equipos

- caudal y contador acumulado;
- nivel del reservorio;
- presión;
- pH;
- turbidez;
- electroválvula en la entrada del reservorio.

La electroválvula no controlará la tubería principal completa del inmueble.
Tendrá control manual local y control remoto desde web/app.

### Estados de sensor

Separar dos conceptos:

- `activo`: ciclo de vida del hardware; retirar definitivamente un sensor.
- `monitoreo_habilitado`: incluir o excluir temporalmente el sensor de alertas,
  analítica y decisiones.

Cuando `monitoreo_habilitado=false`, HidroSense continuará enviando lecturas.
El backend las aceptará para diagnóstico, las marcará como excluidas y conservará
el historial. Esto requiere cambiar el comportamiento actual, que rechaza el
mensaje completo si encuentra un sensor inactivo.

Toda desactivación debe mostrar advertencia, pedir confirmación y registrar actor,
motivo, fecha y valores anterior/nuevo.

### Control seguro de la electroválvula

Implementar como mínimo:

- órdenes autenticadas y autorizadas;
- identificador idempotente por orden;
- expiración y tiempo máximo de ejecución;
- confirmación del estado físico, no sólo de la orden enviada;
- estado `pendiente`, `confirmada`, `fallida`, `expirada` o `cancelada`;
- auditoría de actor, origen, motivo y estado anterior/nuevo;
- operación mecánica local;
- comportamiento seguro sin internet o energía;
- interbloqueos con nivel y salud de sensores;
- desactivación independiente del control remoto.

### Decisiones de seguridad pendientes

Recomendaciones que deben confirmarse antes de implementar:

1. Cierre local automático por nivel máximo crítico, incluso sin internet.
2. Cierre remoto con confirmación simple; apertura remota con reautenticación y
   doble confirmación cuando exista alerta de fuga o sensor no confiable.
3. Electroválvula de baja tensión, estado seguro definido y anulación manual.

## 6. Planes comerciales

El hardware se compra por separado. Los planes no incluyen instalación física.
No fijar precios hasta estimar hardware, instalación, soporte, infraestructura,
mensajería y margen.

### HidroSense Base — gratuito y permanente

Incluido después de comprar al menos un HidroSense:

- una sede;
- hasta dos HidroSense comprados;
- historial detallado móvil de tres meses;
- mediciones, métricas y configuración;
- predicciones y API;
- alertas dentro de la web y futura aplicación móvil;
- atención de alertas;
- soporte regular;
- sin correo ni WhatsApp;
- sin instalación física incluida.

### HidroSense Hogar Plus

- todo Base;
- historial de 12 meses;
- varias sedes/viviendas;
- mayor cantidad de HidroSense;
- notificaciones por correo y WhatsApp;
- reportes y exportaciones ampliados;
- atención prioritaria de tickets y reclamos.

### HidroSense Organización

- todo Base;
- historial de 12 meses o superior según contrato;
- varias sedes;
- mayor cantidad de HidroSense;
- comparación por sede y reservorio;
- notificaciones por correo y WhatsApp;
- reportes organizacionales y exportación;
- atención prioritaria de tickets y reclamos.

### Propuesta de límites por confirmar

| Plan | HidroSense | Sedes lógicas | Historial detallado |
|---|---:|---:|---:|
| Base | 2 | 1 | 3 meses |
| Hogar Plus | 5 | 3 | 12 meses |
| Organización | 10 | 5 | 12 meses o contrato |

No existe un límite comercial de consultas o alertas en uso normal. La API y
mensajería conservarán controles técnicos contra abuso, ataques, reintentos
defectuosos y ciclos infinitos.

"Atención prioritaria" significa que el ticket entra antes que el soporte Base.
No publicar un SLA de horas hasta contar con personal y capacidad demostrada.

### Complementos

- compra de HidroSense adicional;
- licencia mensual por dispositivo adicional cuando exceda el plan;
- instalación física cotizada;
- calibración y mantenimiento;
- historial superior al incluido;
- integraciones o soporte contractual.

### Retención pendiente de confirmación

Recomendación: eliminar lecturas detalladas al superar el límite del plan y
conservar resúmenes mensuales agregados. Al bajar de plan, mantener una ventana de
30 días antes de aplicar la nueva retención. Definir esto en la política de datos
antes de vender el servicio.

## 7. Panel del superadministrador

### Módulos solicitados

- resumen global;
- usuarios y estado de verificación;
- organizaciones y cuentas domésticas;
- administradores globales;
- inventario HidroSense;
- seriales y activaciones;
- planes y derechos;
- recuperaciones y sesiones;
- auditoría;
- salud del sistema;
- métricas de negocio y operación.

### Métricas solicitadas

- usuarios activos, nuevos, bloqueados y desactivados;
- cuentas domésticas y organizaciones;
- HidroSense conectados, desconectados y revocados;
- mediciones aceptadas, duplicadas y rechazadas;
- alertas abiertas, reconocidas y resueltas;
- latencia p50/p95/p99 por endpoint;
- errores por ruta y código;
- retraso de ingesta y analítica;
- volumen de datos y retención;
- consumo de Railway/Supabase y estimación de costo;
- acciones administrativas y accesos privilegiados.

Las consultas de auditoría deben ser paginadas, filtrables y protegidas. Ningún
administrador podrá modificar o borrar eventos de auditoría.

## 8. Escenario de presentación

### Acceso

- Usar el login normal; no crear una URL de demostración.
- La cuenta doméstica de demostración usará `demo@yaku.com`.
- Las direcciones de cuentas privilegiadas y sus contraseñas se suministrarán
  mediante secretos de despliegue, nunca mediante el repositorio.
- Falta definir una cuenta propietaria específica para UDH si se desea demostrar
  también el acceso como usuario de tipo organización. El administrador global
  podrá visualizar y gestionar UDH desde su propio panel.

### Hogar Demo

- tipo: doméstico;
- un reservorio de **1.100 L**;
- un HidroSense virtual;
- operación mayormente regular con anomalías históricas controladas;
- capacidad para configurar, vincular, visualizar y atender alertas.

### Organización UDH

- tipo: organización;
- reservorio principal: **30.000 L**;
- reservorio secundario: **20.000 L**;
- reservorio de contingencia: **10.000 L**;
- un HidroSense virtual por reservorio;
- operación mayormente regular;
- anomalías históricas resueltas;
- una alerta activa de descenso anormal en el reservorio secundario para mostrar
  el flujo de atención.

### Procedencia de los datos

Los datos se generan artificialmente y deben conservar internamente
`origen=simulado`. La experiencia usará las pantallas y autenticación reales, pero
no se falsificará procedencia ni se presentará la simulación como evidencia de
campo o precisión científica.

### Historia y telemetría continua

- Backfill reproducible de seis semanas.
- Cadencia propuesta: cinco minutos.
- Cuatro HidroSense virtuales.
- Aproximadamente 12.096 mensajes históricos por dispositivo si cada dispositivo
  publica individualmente durante seis semanas; validar el volumen final antes de
  cargar.
- Continuidad mediante servicio cron temporal de Railway cada cinco minutos.
- El cron llama la API IoT autenticada; no escribe directamente en tablas.
- Sin dominio público para el emulador.
- Una sola réplica, límites bajos de CPU/RAM y alertas de gasto.
- Ejecución corta e idempotente; si ya existe la secuencia, la API debe responder
  como duplicado sin crear nuevas mediciones.

### Retirada

- Eliminar el cron detiene el consumo, pero no borra Supabase.
- Crear un comando de limpieza con modo `--dry-run` que liste exclusivamente
  cuentas, sedes, HidroSense, mensajes, mediciones, ejecuciones y alertas demo.
- La purga exige confirmación explícita y una copia de seguridad.
- Revocar y retirar todos los secretos del emulador.

## 9. Mejoras de backend y latencia

### Ya preparadas localmente; pendientes de revisión/despliegue

- `GET /api/v1/analytics/overview` para evitar calcular dos veces el mismo rango.
- compresión GZip;
- caché para recursos estáticos y `no-store` para API/autenticación;
- cabecera `Server-Timing`;
- logs con método, plantilla de ruta, estado y duración;
- contrato analítico y pruebas actualizados.

Evidencia local disponible: 96 pruebas aprobadas, 27 integraciones omitidas por
requerir una base externa y verificaciones estructurales de contratos aprobadas.
Volver a ejecutar la suite completa antes de integrar.

### Pendientes

1. Cambiar el frontend para consumir `/analytics/overview`.
2. Crear un endpoint de arranque del dashboard que evite la cascada de consultas.
3. Cargar calibraciones bajo demanda o agregarlas por sede.
4. Medir p50/p95/p99 en el entorno desplegado.
5. Ejecutar `EXPLAIN ANALYZE` con datos representativos antes de crear índices.
6. Confirmar que Railway y Supabase estén en regiones cercanas.
7. Probar dos HidroSense, cuatro y diez usuarios simultáneos como mínimo; para
   presentación se recomienda soportar diez usuarios concurrentes.
8. Evaluar workers y pool de conexiones sólo después de medir CPU, memoria y DB.

## 10. Ciencia de datos

### Estado actual

- pipeline, agregaciones, calidad, cobertura y datasets reproducibles;
- anomalías explicables;
- forecasting de 6/12/24 horas;
- separación temporal y evaluación MAE/RMSE;
- comparación de baselines, regresión y árbol pequeño;
- probabilidades actuales correctamente descritas como heurísticas.

### Pendientes

- seis a ocho semanas o más de datos físicos reales y calibrados;
- eventos confirmados para estimar falsos positivos y falsos negativos;
- criterios de aceptación por variable y horizonte;
- evaluación de campo antes de promover modelos;
- calibración probabilística;
- monitoreo de deriva, cobertura y degradación;
- ejecución analítica supervisada.

La historia demo no sirve como validación científica ni debe mezclarse con datos
físicos para entrenar un modelo de producción.

## 11. Orden de ejecución

### Fase 0 — Seguridad y respaldo

1. Crear rama de trabajo.
2. Revisar cambios locales existentes y no sobrescribir trabajo ajeno.
3. Rotar las contraseñas compartidas durante la planificación.
4. Crear respaldo verificable de Supabase.
5. Registrar versión de esquema, entorno y commit inicial.
6. Configurar límite/alerta de gasto en Railway.

### Fase 1 — Contratos y documentación

1. Actualizar glosario Yaku Insight/HidroSense/sede/instalación física.
2. Formalizar matriz de permisos.
3. Formalizar planes y derechos.
4. Actualizar OpenAPI y contratos IoT sin romper clientes existentes.

### Fase 2 — Datos y autorización

1. Crear migración versionada para roles globales y tipos de usuario.
2. Migrar cuentas actuales con un mapeo explícito.
3. Incorporar plan y derechos por cuenta.
4. Incorporar `monitoreo_habilitado` separado de `activo`.
5. Ejecutar pruebas de aislamiento y concurrencia.

### Fase 3 — Administración

1. API del superadministrador.
2. API del administrador global.
3. Paneles y etiquetas de rol.
4. Usuarios, organizaciones, inventario, activaciones, sesiones y recuperaciones.
5. Auditoría inmutable y métricas.

### Fase 4 — HidroSense y actuadores

1. Provisionamiento y activación.
2. Estados de sensor y monitoreo.
3. Contrato de orden/confirmación de electroválvula.
4. Firmware o emulador con idempotencia y recuperación.
5. Interbloqueos y pruebas de fallo.

### Fase 5 — Planes

1. Servicio central de derechos, sin condicionales dispersos en endpoints.
2. Retención y resúmenes agregados.
3. Canales web/app para Base.
4. Correo/WhatsApp para planes pagados cuando existan proveedores configurados.
5. Cambios y bajas de plan con ventana de 30 días.

### Fase 6 — Presentación

1. Crear seed idempotente para Hogar Demo y UDH.
2. Ejecutar en local/staging y verificar recuentos.
3. Hacer backfill controlado en Supabase desplegado.
4. Crear cuentas mediante el flujo seguro; no insertar contraseñas en SQL plano.
5. Desplegar el cron temporal de Railway.
6. Verificar login normal, datos recientes, dispositivo conectado y alertas.
7. Ensayar retirada completa con `--dry-run`.

### Fase 7 — Validación y despliegue

1. Suite unitaria, contratos y navegador.
2. Integración contra PostgreSQL/Supabase aislado.
3. Pruebas de autorización y auditoría.
4. Pruebas de carga y latencia.
5. Revisión de seguridad de recuperaciones, seriales, activaciones y actuadores.
6. Despliegue gradual y verificación posterior.

## 12. Criterios de aceptación

- Ninguna cuenta accede a recursos de otro cliente salvo roles globales.
- Toda acción privilegiada queda auditada.
- No se almacenan contraseñas, activaciones ni recuperaciones en texto plano.
- El usuario ve su rol/tipo de cuenta en el dashboard.
- Base, Plus y Organización aplican derechos desde un servicio central.
- Un usuario puede vincular/desvincular HidroSense sin provisionar seriales.
- Sensores sin monitoreo no generan alertas ni contaminan analítica.
- La electroválvula no acepta órdenes vencidas, duplicadas o no autorizadas.
- El estado físico del actuador se confirma o la orden falla de forma visible.
- Hogar Demo y UDH funcionan mediante el login real y sin URL paralela.
- Los cuatro HidroSense virtuales continúan reportando cada cinco minutos.
- Los datos demo conservan procedencia sintética y se pueden retirar exactamente.
- La carga de presentación no degrada los objetivos de latencia acordados.
- Existe respaldo y procedimiento de rollback antes de migrar producción.

## 13. Decisiones pendientes para la próxima sesión

1. Confirmar cierre automático local de la electroválvula por nivel crítico.
2. Confirmar reautenticación para apertura remota.
3. Definir estado seguro y tipo eléctrico/mecánico de la electroválvula.
4. Confirmar retención de resúmenes tras vencer el historial detallado.
5. Confirmar límites de HidroSense y sedes para planes pagados.
6. Definir precios en soles y si la licencia por equipo adicional es mensual.
7. Definir garantía, mantenimiento y calibración de HidroSense.
8. Definir correo de la cuenta propietaria de UDH.
9. Definir canales y reglas operativas de soporte prioritario.
10. Definir proveedor futuro para correo y WhatsApp.

## 14. Acciones expresamente excluidas hoy

- No crear usuarios.
- No usar las contraseñas compartidas.
- No escribir en Supabase.
- No desplegar ni configurar Railway.
- No crear el cron.
- No generar seis semanas de datos.
- No enviar correo ni WhatsApp.
- No modificar firmware ni accionar electroválvulas.

