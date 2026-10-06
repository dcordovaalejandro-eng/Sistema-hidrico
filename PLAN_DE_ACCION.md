# Plan de acción maestro — Yaku Insight / HidroSense

Fecha de consolidación: **2026-10-06**  
Estado: **documento vivo aprobado como base de trabajo**  
Objetivo de entrega: **piloto funcional con una instalación real y apoyo de simulación**

Este documento consolida las decisiones tomadas por el propietario del proyecto y
reemplaza, para planificación futura, las decisiones incompatibles de
`docs/PLAN_ACCION_2026-10-01.md`. El documento anterior se conserva como historial.

Una función sólo se considera terminada cuando está implementada, integrada,
probada y demostrable. Tener una pantalla, un contrato o datos simulados no basta.

## 1. Definición del resultado

El objetivo inmediato ya no es un prototipo académico: es un **piloto funcional**.
No existe una fecha límite fija; el avance se organizará por criterios de cierre.

El piloto debe:

- demostrar la plataforma completa de extremo a extremo;
- cubrir al menos el **80 % de la capacidad prevista del producto comercial**;
- operar en una instalación física real;
- poder complementar la instalación con datos y dispositivos simulados claramente
  identificados;
- entregar plataforma funcional, informes, métricas, APK Android instalable,
  código fuente y presentación;
- ser evaluable por ingenieros y doctores en sistemas;
- funcionar permanentemente, no sólo durante una demostración preparada.

El porcentaje de avance se medirá por capacidades aceptadas, no por cantidad de
archivos o pantallas. Cada capacidad tendrá peso, prueba y evidencia.

## 2. Identidad, mercado e idiomas

- **Yaku Insight** es la empresa y la plataforma digital.
- **HidroSense** es la familia de equipos físicos.
- El piloto está orientado a Perú.
- La versión piloto tendrá español e inglés.
- El producto comercial será internacional y la web y la aplicación tendrán al
  menos cuatro idiomas. Se proponen inicialmente español, inglés, portugués y
  francés; los dos últimos quedan por confirmar antes de traducir contenido.
- Moneda, zona horaria, unidades, formatos de fecha, tarifas y textos no se
  codificarán exclusivamente para Perú, aunque Perú sea la primera configuración.
- El logotipo maestro existe y se solicitará al propietario antes de cerrar el
  sistema visual y los entregables.
- Datos empresariales, contacto, términos de servicio y política de privacidad
  permanecen pendientes de redacción.

## 3. Modelo definitivo de cuentas

Sólo existen roles globales de plataforma; **no existen roles por organización**.

```text
Rol de plataforma
├── superadministrador
├── administrador
└── usuario
    ├── doméstico
    └── organización
```

Reglas aprobadas:

- una cuenta no combinará uso doméstico y organizacional;
- un usuario doméstico podrá registrar varias casas o sedes;
- una organización podrá tener varias sedes;
- los permisos del usuario de organización abarcan toda su organización, no se
  asignan por sede;
- superadministrador y administrador pueden gestionar usuarios, invitaciones,
  bloqueo, reactivación y desactivación según sus atribuciones;
- superadministrador y administrador pueden acceder a clientes para soporte;
- todo acceso privilegiado debe quedar auditado y el cliente debe ser notificado;
- sólo el usuario propietario podrá ordenar actuadores de sus recursos; el acceso
  administrativo no implica permiso normal para operar válvulas o bombas.

Recomendación aceptada para la pregunta sobre cuentas mixtas: mantener separadas
las cuentas domésticas y organizacionales. Una persona que necesite ambas usará
cuentas o perfiles separados. Esto simplifica facturación, propiedad y auditoría.

### Eliminación de cuentas

- la solicitud desactiva inmediatamente la cuenta para el usuario;
- la purga se incorpora a una auditoría controlada de fin de mes;
- antes de purgar se genera una previsualización de recursos afectados;
- se preserva durante un año la auditoría mínima legal y de seguridad, sin guardar
  contraseñas, tokens ni contenido que ya no sea necesario;
- el procedimiento debe definir excepciones por deuda, investigación o obligación
  legal antes del lanzamiento comercial.

### Incompatibilidad que debe resolverse

El código actual usa organizaciones, membresías y roles por membresía. Debe
migrarse al modelo global anterior sin dejar un periodo sin autorización. Las
invitaciones futuras serán gestionadas únicamente por administradores de
plataforma; no crearán roles internos de organización.

## 4. Registro, recuperación y vinculación

- El registro es público.
- Una cuenta sin HidroSense puede iniciar sesión, pero su dashboard mostrará un
  estado vacío y el flujo para vincular o adquirir un equipo; nunca datos ficticios
  presentados como propios.
- No se exige verificar el correo antes de vincular en el piloto.
- No habrá acceso con Google u otros proveedores en el piloto.
- La recuperación se solicita en la plataforma; se envía al correo registrado un
  código aleatorio, de un solo uso, con expiración y almacenado mediante hash.
- La recuperación existente parte de `/recuperar-password.html#recuperar`.
- Las invitaciones administrativas podrán enviarse por correo y copiarse como
  enlace.

### Vinculación de HidroSense

- El identificador estará adherido físicamente al HidroSense.
- El cliente vinculará el equipo mediante número de serie.
- Un equipo sólo podrá transferirse después de que el propietario anterior lo
  haya desvinculado.
- Cliente propietario, administrador o superadministrador podrán desvincularlo,
  siempre con auditoría y notificación.
- Si ya está ocupado, la interfaz indicará que el serial está en uso sin revelar
  identidad ni datos del propietario.

**Requisito de seguridad:** un serial corto o predecible no debe actuar como único
secreto de posesión. Para mantener la experiencia de “sólo escanear el serial”, el
QR deberá contener un identificador de alta entropía no secuencial, protegido
contra enumeración y con límites de intentos. Se recomienda conservar además un
código de activación de fábrica de un solo uso para soporte y transferencias.

## 5. Planes y propuesta comercial

El hardware, la instalación física, calibraciones y mantenimiento se cobran por
separado. La garantía propuesta para HidroSense es de **un año**.

| Plan | HidroSense incluidos | Sedes/casas | Historial detallado | Exportación |
|---|---:|---:|---:|---|
| Base | 2 | 2 | 3 meses | Sin PDF; CSV básico por confirmar |
| Hogar Plus | 5 | 5 | 12 meses | CSV y PDF |
| Organización | 10 | 10 | 12 meses o contrato | CSV, PDF e informes por sede |

- Base será gratuito y permanente después de comprar un HidroSense.
- El equipo adicional y su licencia estarán sujetos al plan.
- Al bajar de plan existe un periodo de gracia de 15 días y notificación previa.
- Al vencer el historial detallado se conservarán agregados diarios y mensuales.
  Recomendación: 24 meses en Base y 5 años en planes pagados, salvo solicitud de
  eliminación o una obligación distinta.

### Precios iniciales propuestos

Estos importes son una hipótesis para validar costos y disposición de pago; no son
una tarifa publicada:

| Plan | Precio mensual propuesto | Precio anual propuesto |
|---|---:|---:|
| Base | S/ 0 | S/ 0 |
| Hogar Plus | S/ 29.90 | S/ 299 |
| Organización | desde S/ 149.90 | desde S/ 1,499 |

Antes de aprobarlos se debe calcular costo unitario de hardware, nube/homelab,
mensajería, garantía, reposiciones, soporte, impuestos y margen. Organización
podrá cotizarse por contrato cuando exceda 10 equipos o necesite un SLA.

### Soporte recomendado

- **Base:** atención en horario laboral, por orden de llegada y sin tiempo de
  resolución garantizado.
- **Hogar Plus:** primera respuesta en un día hábil.
- **Organización:** primera respuesta en 8 horas laborales y en 4 horas laborales
  para una incidencia crítica; no prometer atención 24/7 mientras exista un solo
  desarrollador de guardia.

## 6. Costos de agua y recibos

- Todos los tipos de cuenta podrán consultar estimaciones de costo.
- Los administradores gestionarán catálogos de tarifas verificadas.
- El cliente podrá subir recibos posteriores a la instalación para contrastar
  volumen, periodos, conceptos y costo y mejorar la fidelidad de la estimación.
- Los recibos son datos personales: se cifrarán, tendrán acceso restringido y una
  política de retención; nunca se usarán para entrenar modelos sin consentimiento.
- La plataforma debe distinguir estimación, recibo cargado y tarifa oficial. No
  emitirá recibos oficiales.

## 7. Familia de hardware

Se definen tres paquetes comerciales provisionales:

1. **HidroSense Basic:** monitoreo del reservorio.
2. **HidroSense All Control:** monitoreo más electroválvula.
3. **HidroSense Pump Control** (nombre por confirmar): monitoreo, electroválvula y
   bomba eléctrica.

Cada HidroSense monitorea un reservorio completo y puede incorporar:

- caudal;
- nivel;
- presión;
- pH;
- turbidez.

El modelo exacto de ESP32, sensores, fuente, protecciones eléctricas, válvula y
bomba sigue pendiente. El cliente podrá ejecutar calibraciones guiadas, pero la
plataforma conservará fecha, método, patrón usado, responsable y próxima fecha.
El sistema recomendará calibración por tiempo, deriva, autodiagnóstico o lecturas
inconsistentes.

## 8. Comunicación y operación sin internet

- Conectividad inicial: Wi-Fi configurado por el usuario.
- Cadencia inicial: un mensaje cada 10 segundos.
- Transporte principal recomendado: **MQTT sobre TLS con QoS 1**.
- HTTP/HTTPS se mantiene para aprovisionamiento, API y sincronización por lotes de
  mensajes acumulados.
- Cada mensaje tendrá `device_id`, `boot_id`, secuencia, timestamp UTC, origen y
  versión para deduplicar reintentos.
- El firmware será actualizable remotamente con firma, versión, rollback y
  despliegue gradual.

Si se pierde internet, el equipo seguirá midiendo. Recomendación de capacidad:

- mínimo obligatorio: 7 días de mensajes a intervalos de 10 segundos;
- objetivo: 30 días mediante microSD industrial de al menos 4 GB y cola circular;
- al reconectar, enviar lotes en orden sin bloquear las lecturas actuales;
- el servidor deduplica y distingue hora de medición de hora de recepción.

## 9. Actuadores y seguridad física

El control automático por nivel forma parte del piloto inicial. La válvula tendrá
estado seguro **cerrado** ante pérdida de energía. El usuario podrá desactivar el
control remoto. No se exigirá reingresar la contraseña en cada apertura, pero las
acciones sensibles usarán sesión reciente, confirmación explícita y auditoría.

Estados de orden: `pendiente`, `confirmada`, `fallida`, `expirada` y `cancelada`.
Si el equipo no confirma la ejecución, la interfaz mostrará **Orden no recibida** y
no asumirá que el estado físico cambió.

### Correcciones obligatorias antes de conectar hardware real

1. Los datos o dispositivos `simulados` **no podrán accionar** válvulas ni bombas
   físicas. Esta separación debe existir en backend, broker y firmware.
2. Una orden remota no puede quedar vigente dos horas. Se propone expiración de
   60 segundos para una orden inmediata; una programación futura será otro tipo de
   comando con reglas propias.
3. Aunque no se ofrezca un botón local de uso diario, debe existir desconexión de
   emergencia y anulación manual accesible para instalación/mantenimiento.
4. La bomba requiere protección contra funcionamiento en seco, sobrecorriente,
   ciclos rápidos, sensor defectuoso y pérdida de comunicación.
5. El cierre local por nivel máximo debe funcionar sin internet.

Estas condiciones son criterios de seguridad, no funciones opcionales.

## 10. Web

La web actual se reconstruirá como aplicación moderna; la API seguirá siendo la
autoridad de datos y permisos.

- entrada después del login: dashboard/resumen;
- el resumen muestra de forma compacta nivel, caudal, presión, pH, turbidez,
  consumo, costo, alertas, predicción y estado del equipo;
- selector de casa/sede/reservorio en la esquina superior derecha;
- diseño responsivo y modo oscuro;
- español e inglés en el piloto;
- panel independiente para superadministrador y administrador;
- la demostración no tendrá una URL o sistema paralelo: usará cuentas, pantallas y
  autenticación normales y marcará internamente el origen simulado;
- funciones administrativas exactas pendientes de inventario de pantallas.

## 11. Aplicación Android

- Debe conectarse completamente a la misma API del backend.
- Debe ofrecer las mismas capacidades de usuario que la web; las funciones
  internas de superadministración pueden priorizarse para web si se documenta.
- Se entregará un APK instalable; publicación en Google Play queda fuera del piloto.
- Compatibilidad objetivo: Android 11 (2020) o superior.
- Mostrará los últimos datos sincronizados sin conexión, con fecha visible y sin
  fingir que son actuales.
- Permitirá vincular mediante QR.
- Tendrá notificaciones push y no tendrá biometría en esta fase.
- iOS queda para una fase posterior.

Por privacidad, la pantalla bloqueada mostrará por defecto tipo y severidad, no
todos los valores ni la ubicación. El usuario podrá ampliar el detalle desde una
preferencia explícita.

## 12. Alertas y analítica

- Implementar todas las alertas justificables para caudal, nivel, presión, pH,
  turbidez, conectividad, sensor, actuador, consumo y predicción.
- Umbral inicial: desviación del 20 % respecto al rango permitido o línea base,
  complementado por límites físicos y duración mínima.
- Los umbrales serán configurables. Antes de aceptar un valor no recomendado, la
  interfaz mostrará el riesgo y exigirá confirmación.
- Usuario propietario, administrador y superadministrador podrán reconocer,
  resolver o descartar alertas, pero toda intervención conservará actor y motivo.
- Recomendación de agrupación: misma sede, reservorio, variable, clase de evento y
  ventana temporal actualizan un incidente abierto en lugar de crear avisos
  ilimitados.
- Canales del piloto: dentro de la plataforma y notificaciones push.
- Correo y WhatsApp quedan pendientes de proveedor y pertenecerán a planes que los
  incluyan.
- Mantener pronósticos de 6, 12 y 24 horas.
- El usuario confirma si una anomalía fue fuga, uso normal o fallo de sensor.
- Objetivo declarado: 90 % de acierto; antes de aceptar un modelo se traducirá a
  precisión, recall, falsos positivos, falsos negativos y métricas por alerta. Si
  no cumple el criterio aprobado con datos reales, se conserva el baseline o se
  descarta el modelo.

## 13. Infraestructura y operación

El destino comercial previsto es un **homelab**; Railway/Supabase continúa como
entorno actual y posible transición, no como arquitectura definitiva.

Requisitos del homelab:

- HTTPS público, DNS, firewall, segmentación de red y acceso administrativo por
  VPN o red privada;
- PostgreSQL, broker MQTT, almacenamiento de archivos y procesos analíticos
  supervisados;
- monitoreo de CPU, memoria, disco, temperatura, conectividad, certificados,
  colas y errores;
- UPS y apagado controlado;
- segundo destino externo para copias; un respaldo dentro del mismo homelab no es
  suficiente;
- capacidad inicial para 10–20 usuarios concurrentes y pruebas de carga antes del
  piloto permanente.

### Copias recomendadas

- copia incremental o de base de datos diaria;
- copia completa semanal;
- copia mensual cifrada y externa;
- retener 30 copias diarias, 12 mensuales y al menos una anual;
- aplicar regla 3-2-1 y probar restauración trimestralmente;
- el superadministrador custodia credenciales y registra cada restauración.

Aunque inicialmente se indicó que no habría entorno separado, una instalación real
con control automático exige como mínimo una base de pruebas aislada, broker de
pruebas y modo simulador. No se probarán migraciones ni órdenes nuevas directamente
sobre producción.

## 14. Privacidad, auditoría y retención

- Obtener consentimiento informado para recopilar consumo y telemetría.
- No recopilar datos de alumnos, pacientes u ocupantes que no sean necesarios.
- Auditorías técnicas y administrativas: retención de un año.
- Accesos privilegiados: registrados y notificados al cliente.
- Secretos, contraseñas y códigos de recuperación nunca se guardan en texto plano.
- Definir política de privacidad, términos, encargado de datos y proceso de
  solicitudes antes de incorporar usuarios externos.

## 15. Fases de ejecución

### Fase 0 — Congelar la especificación

1. Aprobar este documento y resolver pendientes críticos.
2. Convertir el 80 % comercial en una matriz ponderada de capacidades.
3. Inventariar pantallas web/móvil y endpoints faltantes.
4. Definir modelos físicos y esquema eléctrico/hidráulico.

### Fase 1 — Identidad, roles y planes

1. Migrar de roles por organización a roles globales.
2. Implementar cuentas domésticas/organización y múltiples sedes.
3. Implementar derechos de Base, Plus y Organización.
4. Implementar desactivación y purga auditada de fin de mes.

### Fase 2 — Reconstrucción web y administración

1. Crear la nueva aplicación web bilingüe y responsiva.
2. Implementar dashboard resumido y selector de sede.
3. Implementar paneles de administrador y superadministrador.
4. Incorporar modo oscuro, accesibilidad y estados vacíos.

### Fase 3 — Android completo

1. Sustituir datos demo por API real en todas las pantallas.
2. Igualar las funciones del usuario web.
3. Añadir caché offline, QR y push.
4. Generar y probar APK en Android 11 o superior.

### Fase 4 — HidroSense e ingesta

1. Elegir hardware y documentar BOM.
2. Implementar MQTT/TLS, buffer offline y OTA segura.
3. Integrar los cinco sensores y calibración guiada.
4. Validar instalación real y recuperación de desconexiones.

### Fase 5 — Control seguro

1. Implementar contratos de órdenes y confirmaciones.
2. Integrar electroválvula y luego bomba con interbloqueos.
3. Separar simulación y mundo físico.
4. Completar pruebas de fallos antes de habilitar automatización.

### Fase 6 — Analítica, costos e informes

1. Ejecutar analítica supervisada periódica.
2. Validar alertas y pronósticos con datos reales.
3. Incorporar recibos y conciliación de tarifas.
4. Generar informes, métricas, CSV/PDF según plan.

### Fase 7 — Homelab y aceptación

1. Montar infraestructura, monitoreo, UPS y copias externas.
2. Migrar mediante ensayo y rollback.
3. Ejecutar pruebas de seguridad, carga, recuperación y campo.
4. Preparar código, APK, informes, métricas y presentación.
5. Someter el piloto a evaluación técnica.

## 16. Criterios mínimos de cierre del piloto

- instalación física real transmitiendo los cinco tipos de medición disponibles;
- simulación claramente identificada y aislada de actuadores;
- registro, recuperación, vinculación, múltiples sedes y selección de sede;
- roles globales y ausencia comprobada de acceso cruzado;
- web bilingüe reconstruida y aplicación Android conectada;
- alertas dentro de plataforma y push;
- pronósticos 6/12/24 horas con métricas y límites visibles;
- control automático seguro de la válvula y, si integra el paquete, de la bomba;
- funcionamiento offline y sincronización sin duplicados;
- planes y derechos aplicados desde un servicio central;
- costos estimados y carga protegida de recibos;
- panel de administración, auditoría y notificación de acceso privilegiado;
- despliegue permanente, copias restaurables y monitoreo;
- pruebas automatizadas, de navegador, Android, carga, seguridad y campo;
- entregables: plataforma, código, APK, informe, métricas y presentación;
- matriz ponderada que demuestre al menos 80 % del producto comercial.

## 17. Pendientes por decidir

1. Modelos exactos de ESP32, sensores, válvula, bomba y protecciones.
2. Nombre comercial del paquete con bomba.
3. Portugués/francés u otros dos idiomas comerciales.
4. Dominio público definitivo.
5. Proveedores de correo, push y WhatsApp.
6. Pantallas administrativas exactas.
7. Política final de CSV en Base.
8. Precios después de calcular costos y validar mercado.
9. Propietario y correo de la cuenta organizacional de demostración.
10. Texto legal, política de privacidad y consentimiento.
11. Definición estadística exacta del objetivo “90 % de acierto”.

## 18. Registro de avance

### 2026-10-06 — Diseño inicial del prototipo físico

- Se creó `hardware/` con arquitectura v0.1, BOM, cableado, ficha de instalación y
  plan de pruebas.
- Se seleccionó provisionalmente ESP32-S3, ADS1115, nivel A02YYUW, presión
  SEN0257, pH SEN0169-V2 y turbidez industrial RS-485 SEN0710.
- Se mantuvo MQTT/TLS como transporte principal y microSD como cola offline.
- No se compró, montó ni energizó hardware.
- La compra queda bloqueada hasta completar la ficha de instalación, en especial
  diámetro de tubería, altura del reservorio, presión, energía y señal Wi-Fi.
