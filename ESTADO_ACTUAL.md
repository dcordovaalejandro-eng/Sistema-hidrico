# Estado actual — Yaku Insight / HidroSense

Fecha de verificación: **2026-10-06**  
Referencia de objetivo: [`PLAN_DE_ACCION.md`](PLAN_DE_ACCION.md)

Este documento describe lo que el repositorio y el despliegue hacen ahora. No
confunde código, contrato, interfaz o simulación con una capacidad validada en
campo.

## Resumen ejecutivo

El sistema cuenta con un backend FastAPI amplio, base PostgreSQL/Supabase,
autenticación, administración del modelo anterior, ingesta HTTP, analítica,
estimaciones tarifarias y una web conectada. El despliegue actual en Railway
responde y la web pública carga.

Todavía **no es el piloto funcional definido en el plan maestro**. Las principales
brechas son: modelo definitivo de roles globales, reconstrucción web, aplicación
móvil conectada en todas sus pantallas, MQTT, hardware/firmware real, cinco
sensores, válvula/bomba, push, cuatro idiomas comerciales, homelab y validación de
campo.

## Evidencia verificada en esta revisión

- Backend: **96 pruebas aprobadas, 27 omitidas y 2 advertencias**.
- Las 27 omitidas corresponden principalmente a integraciones que requieren bases
  o servicios externos; por eso el resultado no certifica Supabase, hardware ni
  producción completa.
- Web: pasaron las pruebas de smoke, marca, analítica y navegador para landing y
  dashboard.
- Despliegue Railway comprobado por HTTP:
  - `/health/live`: 200;
  - `/`: 200, título `Yaku Insight | Water Intelligence System`;
  - `/recuperar-password.html`: 200.
- No se realizó escritura, creación de usuarios, envío de correo ni acción sobre
  hardware durante esta verificación.

## Capacidades que existen ahora

### Backend y API

- FastAPI con configuración por variables de entorno.
- Conexión objetivo actual a PostgreSQL/Supabase mediante SQLAlchemy/Psycopg.
- Diagnósticos de proceso vivo y disponibilidad de base/esquema.
- Manejo centralizado de errores, temporización y cabeceras de seguridad/caché.
- OpenAPI generado por la aplicación y contratos versionados en `contracts/`.

### Autenticación y cuenta

- Registro por correo y contraseña.
- Login web con cookies seguras y login Android con tokens.
- Renovación, logout, perfil y cambio de contraseña.
- Solicitud/verificación de correo y solicitud/confirmación de recuperación.
- Sesiones revocables y política de contraseña.

Limitación: el modelo implementado todavía se apoya en organizaciones,
membresías y roles por membresía. No representa aún el modelo definitivo de
superadministrador, administrador y usuario doméstico/organización.

### Administración implementada

- Creación y consulta de organizaciones e instalaciones del modelo vigente.
- Consulta y cambio de miembros/roles del modelo vigente.
- Invitaciones con aceptación y revocación.
- Vinculación y desvinculación de dispositivos provisionados.
- Consulta de dispositivos y sensores.
- Registro y consulta de calibraciones.
- Configuraciones operativas por instalación.

Limitaciones:

- no existe todavía el panel definitivo de superadministrador;
- no están aplicados los planes Base, Hogar Plus y Organización;
- no existe la purga auditada de fin de mes;
- no se ha migrado a múltiples casas/sedes bajo el nuevo modelo global;
- la vinculación segura definitiva por QR/serial sigue por adaptar.

### Telemetría

- Existe ingesta HTTP en `POST /api/v1/iot/mensajes`.
- Valida contrato, dispositivo, sensores, magnitudes, unidades, timestamps y
  rangos según el modelo implementado.
- Deduplica mediante identificadores de arranque/secuencia.
- Distingue procedencia real y simulada.
- Existen contratos y ejemplos válidos, inválidos, duplicados y rechazados.
- Existe un generador reproducible de datos simulados.

Limitaciones:

- MQTT/Mosquitto no está integrado como flujo operativo;
- no existe firmware HidroSense en el repositorio;
- no existe buffer físico offline ni sincronización probada desde ESP32;
- no se han integrado ni validado en campo caudal, nivel, presión, pH y turbidez;
- no existe OTA segura.

### Analítica

- Agregaciones y procesamiento reproducible de series.
- Patrones por punto de medición.
- Reglas explicables para consumo elevado, nocturno y continuo.
- Pronósticos de 6, 12 y 24 horas cuando hay historia suficiente.
- Bandas de incertidumbre y evaluación MAE/RMSE en herramientas offline.
- Alertas predictivas, incidentes, historial y notificaciones internas.
- Ejecución analítica manual y ejecutor separado programable.
- Endpoint consolidado `/api/v1/analytics/overview`.

Limitaciones:

- los modelos no están validados con seis a ocho semanas de datos físicos;
- las probabilidades son heurísticas, no calibradas;
- no existe evidencia de 90 % de acierto en campo;
- la ejecución periódica debe configurarse como proceso supervisado;
- no hay monitoreo de deriva operativo.

### Costos y tarifas

- Existe calculadora manual de tarifas.
- Existe estimación por contrato con tarifas versionadas y desglose.
- Se separa volumen medido y volumen futuro declarado.
- Se preservan moneda, fuente y supuestos.

Limitaciones:

- no hay tarifas oficiales cargadas y verificadas;
- no existe carga de recibos por el cliente;
- no existe conciliación recibo–medición;
- no se generan recibos oficiales;
- planes, pagos y facturación de suscripción no están implementados.

### Web

- Landing, login, recuperación y restablecimiento.
- Dashboard conectado a la API, sin inventar valores cuando faltan datos.
- Resumen analítico, gráficas, filtros y alertas.
- Configuración de cuenta, organizaciones, instalaciones e inventario del modelo
  actual.
- Invitaciones, calibraciones y configuración operativa.
- Diseño responsivo probado en Chrome y cabeceras para servir web/API desde el
  mismo origen.
- Existe una demostración pública separada y etiquetada como simulada.

Limitaciones frente al plan nuevo:

- está desarrollada principalmente en HTML/CSS/JavaScript y debe reconstruirse;
- no tiene todavía el selector definitivo de múltiples casas/sedes;
- no ofrece los paneles globales definitivos;
- no tiene internacionalización completa español/inglés;
- no tiene cuatro idiomas comerciales;
- el modo oscuro y la matriz final de pantallas están pendientes;
- la demo separada debe migrar al flujo normal de cuentas.

### Aplicación móvil

- Proyecto React Native/Expo existente.
- Login conectado al endpoint Android.
- Persistencia local de sesión.
- Navegación básica: Resumen, Alertas y Perfil.
- Base visual ejecutable y datos demo reutilizables.

Limitación crítica: después del login, Resumen y Alertas siguen usando datos demo
o snapshots locales; no consultan las mediciones, analítica ni alertas reales del
usuario. Tampoco existen todavía administración completa, múltiples sedes, QR,
push, caché offline formal, control de actuadores ni APK final validado.

### Hardware y actuadores

Estado actual: **diseño v0.1 documentado; no ensamblado ni validado**.

- existe arquitectura, BOM provisional, cableado, ficha de instalación y plan de
  pruebas en `hardware/`;
- existen modelos provisionales de controlador y sensores, sujetos al levantamiento
  de la instalación;
- sin firmware ESP32 versionado;
- sin integración MQTT real;
- sin electroválvula o bomba controlada;
- sin confirmación física de órdenes;
- sin interbloqueos ni pruebas de pérdida de red/energía;
- sin instalación real documentada.

## Infraestructura actual

- Aplicación web/backend accesible en Railway.
- PostgreSQL/Supabase es el destino documentado actual.
- Cloudflare está previsto como DNS/proxy en la documentación existente.
- El proceso analítico automático necesita un servicio o programador separado.
- SMTP real no está confirmado como configurado y validado.
- Push y WhatsApp no están configurados.
- El homelab definitivo todavía no existe en el repositorio ni está documentado
  como despliegue probado.

## Diferencia respecto del piloto objetivo

| Área | Estado actual | Estado requerido |
|---|---|---|
| Roles | Membresías y roles por organización | Roles globales únicamente |
| Web | Funcional sobre stack actual | Reconstruida, bilingüe, modo oscuro |
| Android | Login real, contenido mayormente demo | Todas las funciones conectadas y APK |
| IoT | HTTP y simulador | MQTT/TLS, firmware, buffer y OTA |
| Sensores | Contratos/datos | Cinco variables validadas en instalación real |
| Actuadores | No implementados | Válvula automática segura y paquete con bomba |
| Alertas | Internas y analíticas | Internas, push y validación de campo |
| Tarifas | Motor sin catálogo oficial | Tarifas verificadas y recibos protegidos |
| Idiomas | Principalmente español | ES/EN piloto; mínimo cuatro comercial |
| Infraestructura | Railway/Supabase | Homelab permanente, monitoreado y respaldado |
| Evidencia | Pruebas locales/web | Campo, carga, seguridad, restauración y evaluación |

## Próximo bloque recomendado

1. Aprobar el plan maestro y la matriz ponderada del 80 %.
2. Diseñar la migración segura hacia roles globales y múltiples sedes.
3. Definir el inventario exacto de pantallas y endpoints.
4. Elegir hardware y diseñar las salvaguardas eléctricas/hidráulicas.
5. Reconstruir la web y conectar completamente Android.
6. Implementar MQTT, firmware y banco de pruebas antes de la instalación real.

## Regla de actualización

Actualizar este archivo después de cada bloque aceptado. Mover una función de
“pendiente” a “actual” sólo cuando exista evidencia reproducible: prueba, captura,
métrica, registro de despliegue o acta de ensayo de campo.
