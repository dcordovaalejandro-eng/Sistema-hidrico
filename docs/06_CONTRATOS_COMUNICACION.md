# Hito 6 — Contratos API e IoT

Versión de contrato 0.1.0; sobre IoT schema_version=1. Compatible conceptualmente con esquema 004. Estado: especificación para implementación, no endpoints funcionando. La aprobación funcional pendiente de serial + activación y verificación de identidad sigue pendiente.

## Archivos y precedencia

- [OpenAPI JSON](../contracts/openapi.json): rutas, cuerpos, respuestas y autenticación de web/Android/HTTP IoT.
- [JSON Schema IoT](../contracts/iot-v1.schema.json): estructura del mismo mensaje usado por HTTP y MQTT.
- [Ejemplos](../contracts/examples/telemetria_simulada.json): telemetría simulada; también hay estado, reloj desconocido y un caso deliberadamente inválido.
- [Verificador local](../contracts/verify-contracts.cjs): referencias y casos estructurales, sin dependencias externas.

OpenAPI define forma y códigos; este documento añade reglas de negocio, límites y transacciones. Ante contradicción, detener implementación del campo afectado y corregir ambos. El contrato sigue [OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0) y usa [JSON Schema 2020-12](https://json-schema.org/draft/2020-12). El verificador local no sustituye un validador completo de esos estándares.

## 1. Convenciones HTTP

Base `/api/v1`; JSON UTF-8. Localhost es solo desarrollo; piloto mediante HTTPS. IDs BIGINT y secuencia IoT son cadenas decimales; el backend comprueba rango unsigned de 64 bits. Volúmenes DECIMAL salen como texto exacto; valores DOUBLE como números JSON finitos. NaN e Infinity se rechazan.

Fechas en formato RFC3339 UTC con `Z`, máximo tres decimales de segundo. El servidor rechaza fechas inexistentes, precisión excesiva y rangos invertidos. Consultas desde/hasta representan intervalo [desde,hasta); máximo propuesto 31 días por petición. Granularidad horaria/diaria se agrupa usando zona de instalación, inicialmente America/Lima. Las fechas de frontera de salida siguen siendo UTC.

Listas: `datos` y `siguiente_cursor` nullable. `limite` predeterminado 50, máximo 100. Orden estable por ID; en históricos por (capturado_en,id), colocando fechas NULL en una consulta de calidad separada, fuera del filtro temporal normal. El cursor es opaco, firmado y vinculado a filtros/organización; no constituye permiso. API revalida membresía en cada página. Lecturas desconocidas no se convierten en cero.

PATCH de los recursos definidos con un Input completo significa reemplazar los campos editables de ese Input; no permite cambiar IDs ni pertenencia. MiembroPatch admite solo los campos enviados y exige al menos uno. Campos desconocidos se rechazan. DELETE de infraestructura significa baja lógica, no borrado. DELETE de dispositivo revoca comunicación, conserva historial y no libera serial.

No mover sensor/dispositivo/punto con histórico entre ámbitos por PATCH: devolver 409 `HISTORICO_INMUTABLE`. La UI consultará el resultado antes de reenviar un POST incierto. No existe todavía un almacén genérico de Idempotency-Key; no se promete idempotencia universal.

CSV: máximo 10000 filas, intervalo máximo 31 días; exceso devuelve 422 `EXPORTACION_DEMASIADO_GRANDE`, nunca truncamiento silencioso. Incluye origen y unidades; neutralizar fórmulas en texto. Comparaciones se construyen con consultas separadas para instalaciones autorizadas. No exportar secretos ni datos personales innecesarios.

## 2. Sesiones, permisos y errores

Login web responde acceso en JSON y renovación mediante cookie HttpOnly, Secure, SameSite=Strict, Path=/api/v1/auth/web. Emite además un token CSRF no secreto de autenticación accesible al cliente, ligado a la sesión; refresh exige cookie y X-CSRF-Token coincidente, valida Origin y no admite orígenes externos. Login también verifica Origin para evitar login CSRF. CORS permite únicamente los orígenes configurados, nunca comodín con credenciales.

Actualización del hito 8: cookie csrf_token usa Path=/ para que el frontend del mismo origen pueda leerla; la cookie HttpOnly refresh_token conserva Path=/api/v1/auth/web. Ambos paths se respetan al borrar cookies.

Login Android devuelve acceso y refresh_token; el segundo se almacena mediante almacenamiento seguro del sistema. Endpoints web/android separados impiden que un cliente web solicite accidentalmente renovación en JSON. Refresh Android recibe renovación en el cuerpo y rota; su ausencia de JWT en OpenAPI no significa acceso libre: el token de renovación se autentica en el servicio.

JWT válido requiere sesión y usuario activos. Cada operación de organización comprueba membresía actual, rol y pertenencia de todos los IDs del path/body. `x-permisos` documenta el requisito, pero no lo implementa. Miembro corresponde a cualquiera de los cuatro roles activos. Un usuario registrado sin organización puede consultar perfil/catálogos, crear organización, vincular tras crearla o aceptar invitación.

Logout revoca sid y borra cookies web (incluido CSRF) usando sus mismos paths; aunque el navegador retenga un token, ya no funciona. Cambio/recuperación de contraseña revoca todas las sesiones. Renovación reutilizada revoca la familia; los clientes serializan solicitudes de renovación. Parámetros iniciales: acceso 15 minutos y sesión siete días, como en arquitectura.

Registro no prueba propiedad del correo. Solicitudes de verificación/recuperación devuelven 202 genérico exista o no la cuenta, sin token en respuesta. Aceptación de invitación exige correo verificado coincidente. Invitación creada responde metadatos sin token; el adaptador de correo entrega el secreto al destinatario. Esta elección concreta requiere configurar el canal antes del piloto. Creación de organización e incorporación del primer administrador son atómicas.

| HTTP | Código funcional típico | Acción del cliente |
| --- | --- | --- |
| 400 | JSON_INVALIDO | Corregir formato; no reintentar igual. |
| 401 | SESION_INVALIDA / DISPOSITIVO_NO_AUTORIZADO | Renovar una vez si procede; luego iniciar sesión o revisar provisionamiento. |
| 403 | PERMISO_DENEGADO / EMAIL_NO_VERIFICADO | No repetir operación con el mismo permiso. |
| 404 | RECURSO_NO_DISPONIBLE | Incluye ID ajeno; no revela otro propietario. |
| 409 | ESTADO_CAMBIO / CLAVE_IOT_CONFLICTIVA / VINCULACION_NO_DISPONIBLE | Actualizar estado; no repetir ciegamente. |
| 413 | MENSAJE_DEMASIADO_GRANDE | Reducir petición. |
| 422 | VALIDACION / RANGO_FISICO_INVALIDO | Mostrar campos inválidos sin eco de secretos. |
| 429 | DEMASIADOS_INTENTOS | Respetar Retry-After. |
| 503 | SERVICIO_NO_DISPONIBLE | Reintento limitado con espera creciente y variación aleatoria. |

Errores uniformes: codigo, mensaje, request_id y detalles[{campo,codigo}]. 204 no tiene cuerpo. Los errores inesperados usan 500 con el mismo formato, nunca trazas. No cachear respuestas de autenticación. No escribir contraseñas, activaciones ni tokens en logs.

## 3. Gestión y reglas sobre esquema 004

| Operación | Regla de servicio obligatoria |
| --- | --- |
| Vinculación | Bloquear equipo provisionado; comprobar serial canónica, código vigente, organización/instalación activas; insertar dispositivo, consumir activación y auditar juntos. |
| Repetición de vinculación | Si ese código ya fue consumido por el mismo usuario hacia la misma instalación, devolver equipo existente con 200; otra combinación devuelve conflicto genérico. No emitir código nuevo. |
| Invitación | Verificar emisor y receptor, bloquear invitación; crear membresía sin sobreescribir un rol activo existente. Revocación conserva historial. |
| Cambio de miembro | Bloquear organización y conservar un administrador activo; no confiar en el rol enviado por cliente como autorización. |
| Reservorio | Capacidad/altura positivas. Primera geometría soportada: sección constante, volumen=capacidad_l*nivel_cm/altura_util_cm. Otros depósitos requieren ampliar contrato, no fingir equivalencia. |
| Punto | Funciones nivel/entrada/salida de reservorio exigen reservorio de la misma instalación. |
| Calibración | Número de versión asignado por servidor; no solapar vigencias. mínimo <= máximo; rango y factor coherentes con sensor. |
| Configuración | Versión asignada por servidor; bloquear instalación y prohibir misma fecha de vigencia. desconexion_s > cadencia_s. |
| Regla de alerta | Punto de la instalación; unidad según tipo: flujo_continuo litros_minuto, consumo_inusual litros_hora, nivel_bajo porcentaje. Porcentaje 0–100 y punto vinculado a reservorio. |
| Transición de alerta | Comparar estado_esperado bajo bloqueo. Abierta→reconocida/resuelta/descartada; reconocida→resuelta/descartada. Terminal no reabre: nuevo episodio. Registrar motivo/actor y fecha junto con cambio. |

Los nombres JSON `geometria`, `parametros` se guardan en columnas geometria_json/parametros_json. La API recibe magnitudes físicas ya convertidas por firmware con calibración provisionada; no aplica dos veces factor/offset. La calibración documenta el factor aplicado y el rango aceptado. En sensor de caudal, magnitud `caudal_lmin` calibra caudal y el contador derivado por integración en el firmware; versión seleccionada por sensor y fecha. Si cambia la calibración del totalizador, debe iniciar nueva contador_epoch. Un totalizador independiente con factor distinto requiere otro canal o ampliar el contrato antes de usarlo.

Las respuestas públicas omiten credencial_ref, token_hash y manifiestos privados. Dashboard obtiene consumo diario de puntos definidos como frontera de consumo; no suma todos los puntos de una instalación. Falta de configuración hidráulica produce sin_datos/valor NULL con evidencia técnica, no doble conteo.

## 4. IoT común a MQTT y HTTP

HTTP POST `/api/v1/iot/mensajes`, Bearer de dispositivo. MQTT TLS con credencial individual y ACL por serial. Payload máximo propuesto 16 KiB, 32 lecturas. La identidad autenticada, el UID del tópico y el UID del mensaje deben coincidir; origen debe coincidir con inventario. No se aceptan IDs de organización ni instalación enviados por firmware.

| Tópico | Publica | Recibe | Retained / QoS propuestos |
| --- | --- | --- | --- |
| hidrico/v1/dispositivos/{uid}/telemetria | Equipo de ese UID | Receptor de ingesta | No / 1 |
| hidrico/v1/dispositivos/{uid}/estado | Equipo de ese UID | Receptor de ingesta | No / 1 |
| hidrico/v1/dispositivos/{uid}/recepcion | Receptor de ingesta | Equipo de ese UID | No / 1 |

`tipo=telemetria` exige al menos una lectura; `tipo=estado` exige lecturas vacías y sirve como señal de comunicación. No se prescribe LWT en estos tópicos, para evitar reutilizar secuencias de mensajes antiguos. Comandos y confirmaciones de control P1 quedan reservados y sin ACL habilitada hasta definir su contrato seguro.

El mismo boot_id identifica un arranque. `secuencia` aumenta en cada mensaje, compartida entre telemetría y estado; reintentos conservan clave y contenido originales. No se exige orden de llegada. UUID en minúsculas; secuencia unsigned 64-bit en cadena decimal. Una época de contador cambia al reiniciar/recalibrar el acumulado, incluso si el dispositivo no reinicia.

Se prohíben dos lecturas del mismo (canal,magnitud) dentro del mensaje; canal debe identificar un sensor activo del dispositivo. Parejas: caudal→caudal_lmin/contador_l, nivel→nivel_cm, presion→presion_kpa. Unidades implícitas en magnitud; no aceptar cambios de unidad silenciosos.

reloj_valido=true requiere fecha válida. Reloj sin fecha admite NULL; fecha reportada pero no confiable puede conservarse con reloj_valido=false, pero el pipeline no la usa como referencia temporal validada. Los mensajes de reloj no confiable no generan falsas lecturas en la hora de recepción. Desfase futuro superior a cinco minutos con reloj_valido=true devuelve 422 RELOJ_FUTURO; lecturas antiguas auténticas se conservan y se envían a reprocesamiento con su calidad. El umbral es configurable y se probará con hardware.

Calidad válida/sospechosa requiere número >=0 y compatible con calibración. sin_dato exige valor NULL y error_codigo; invalida exige error_codigo y puede conservar número finito fuera de rango como evidencia. Un mensaje estructuralmente inválido se rechaza completo, sin inserción parcial. Valores etiquetados válida fuera del rango configurado también se rechazan, en lugar de mutarlos silenciosamente. El firmware puede reenviarlos como invalida usando nueva secuencia.

No existe lectura de prueba real en los ejemplos: todos declaran origen simulado.

## 5. Persistencia, respuestas y reintentos

La ingesta confirma solo después del commit de sobre, lecturas y actualización de última comunicación. MQTT PUBACK no acredita escritura en MySQL. El firmware mantiene su copia hasta confirmación de aplicación, con almacenamiento/capacidad aún pendientes de hardware.

```json
{
  "schema_version": 1,
  "uid": "SIM-CASA-01",
  "boot_id": "00000000-0000-4000-8000-000000000001",
  "secuencia": "1",
  "estado": "persistido",
  "mensaje_id": "123",
  "recibido_en": "2026-09-19T20:00:01.000Z"
}
```

Primera persistencia HTTP: 201. Repetición idéntica: 200 con estado duplicado, mismo mensaje_id y recibido_en original; MQTT usa el mismo esquema de confirmación. Comparar payloads por estructura JSON normalizada (orden de claves irrelevante, orden de lecturas conservado), sin confiar en texto serializado. Misma clave y contenido diferente: 409 CLAVE_IOT_CONFLICTIVA, sin reemplazar el histórico. El contrato no exige guardar un hash adicional: comparación contra cuerpo_json basta inicialmente.

Una repetición confirmada de un equipo aún autorizado puede actualizar su última comunicación con la hora actual; no altera recibido_en del sobre original ni suma consumo. Equipo revocado no obtiene confirmación por presentar una clave antigua.

Rechazo MQTT autenticado usa schema_version, UID/boot_id/secuencia si son recuperables, estado rechazado, codigo y reintentable. Si faltan identificadores correlacionables, registrar error técnico y descartar; no emitir una confirmación que el equipo pueda confundir con aceptación. El esquema de rechazo está en `iot-recepcion.schema.json`. Evitar exponer datos de otro equipo en errores.

Errores permanentes (validación, conflicto) no se reintentan iguales. Errores transitorios (DB no disponible) no reciben persistido: espera inicial un segundo, crecimiento exponencial hasta 60 segundos con variación aleatoria. Recuperar conexión y conservar clave/cuerpo. Capacidad de cola y política de desborde se cierran con firmware; no prometer entrega ilimitada.

## 6. Alcance de esta versión y pruebas pendientes

Se especifica el núcleo P0 y parámetros básicos de configuración. Tarifas, push, control y carga de modelos no se exponen como endpoints terminados. Entrenamiento es procedimiento técnico interno; se consultan resultados. Predicciones sin historial responden 200 con estado historial_insuficiente y datos vacíos, no cifras inventadas.

Pruebas locales: JSON legible, referencias internas resolubles, parámetros de path presentes, IDs de operación únicos, paridad del esquema IoT embebido y ejemplos estructurales. Aún no se ejecuta ninguna petición real ni se prueba autorización; falta validar OpenAPI/JSON Schema con herramientas completas durante hito 7 y convertir las reglas semánticas en tests de backend.

Siguiente entregable: hito 7, FastAPI con configuración, conexión MySQL, manejo uniforme de errores y primer flujo implementado a partir de estos contratos. No se cambia el SQL en este hito.
