# Hito 4 — Revisión y diseño del modelo de datos

Versión 0.1 · 19 de septiembre de 2026.

Fuentes: [requisitos](02_REQUISITOS_SISTEMA.md), [arquitectura](03_ARQUITECTURA_TECNICA.md) y [SQL 001](../database/001_esquema_inicial.sql).

Estado: revisión estática y diseño documental completados. No se ha ejecutado MySQL ni se han aplicado migraciones; la validación técnica de ejecución corresponde al hito 5. Las decisiones de activación e identidad pendientes en los hitos anteriores siguen siendo propuestas.

## 1. Resultado y entregables

El esquema contiene 30 tablas funcionales y una de versiones, con 250 campos. Es una base aprovechable, pero todavía no cubre todos los requisitos de incorporación, autenticación y recuperación de procesos. Se conservará la versión 001 y se implementarán ampliaciones mediante migraciones.

- [Diccionario completo del esquema actual](04_DICCIONARIO_DATOS.md): campos, tipos, nulabilidad, valores por defecto, claves y restricciones.
- [Diagramas entidad-relación](04_DIAGRAMAS_ER.md): relaciones actuales por dominio y ampliaciones propuestas por separado.
- Este documento: hallazgos, decisiones, entidades nuevas, reglas de integridad y plan de pruebas/migraciones.

La lectura explícita en UTF-8 muestra acentos correctos. No se propone una conversión de codificación ni reparar textos que solo se habían mostrado incorrectamente en la terminal.

## 2. Inventario y alcance

| Dominio | Tablas existentes | Decisión |
| --- | --- | --- |
| Identidad y pertenencia | usuarios, organizaciones, roles, membresias | Conservar; ampliar autenticación e invitaciones. Un rol por organización. |
| Infraestructura | sectores, instalaciones, reservorios, puntos_medicion, dispositivos_iot, sensores, calibraciones_sensor | Conservar. Instalación representa sede o vivienda; sector clasifica actividad. |
| Telemetría | mensajes_iot, mediciones | Conservar sobre y lecturas escalares; reforzar tratamiento de tiempos desconocidos. |
| Analítica | consumo_historico, modelos_ml, patrones_consumo, predicciones, anomalias | Conservar; procesos controlan origen, calidad y ámbito de modelos. |
| Operación | configuraciones, alertas, notificaciones, auditoria | Ampliar contexto de alertas y reusar auditoría para transiciones. |
| Control P1 | actuadores, estados_actuador, acciones_control | Mantener esquema; no activar control por existir tablas. |
| Tarifas P1 | empresas_agua, tarifas, tarifa_tramos, contratos_agua, costos_estimados | Mantener; resolver propiedad de tarifas antes de permitir edición por clientes. |
| Versionado | esquema_versiones | Conservar; no equivale a ejecutor automático de migraciones. |

No crear tablas de usuarios separadas para hogares, universidad, web o Android. La misma persona puede pertenecer a ambas organizaciones. Tampoco duplicar mediciones en tablas por plataforma ni crear un dataset ML como copia obligatoria de cada tabla operacional.

## 3. Hallazgos prioritarios

| ID | Evidencia en 001 | Consecuencia | Resolución propuesta |
| --- | --- | --- | --- |
| D-01 | usuarios no contiene sesiones ni renovación | Logout y cambio de contraseña no pueden revocar una sesión persistida | Agregar sesiones y renovaciones; consultar estado en cada petición. |
| D-02 | No existen invitaciones ni prueba de verificación de correo | No se puede garantizar destinatario y aceptación de un solo uso | Agregar invitaciones y desafíos de cuenta; usuarios.email_verificado_en. |
| D-03 | dispositivos_iot requiere instalacion_id | No representa equipos provisionados sin dueño | Inventario previo separado; crear dispositivo operativo al reclamar. |
| D-04 | mensajes_iot.capturado_en y mediciones.capturado_en son NOT NULL aunque reloj_valido puede ser falso | Reloj desconocido obliga a inventar una fecha o rechazar todo el sobre | Permitir NULL cuando no exista tiempo; conservar hora de recepción obligatoria y distinguir fecha reportada no confiable. |
| D-05 | alertas puede no tener anomalia_id ni prediccion_id, y no tiene origen ni dispositivo/punto | Una alerta de desconexión carece de contexto estructurado y origen verificable | Agregar tipo, origen, referencias opcionales a dispositivo/punto y evidencia versionada. |
| D-06 | auditoria exige organización y usuario puede ser NULL | Registro de usuario y provisionamiento antes de organización no caben correctamente | Permitir organización NULL para eventos de plataforma y añadir actor_servicio; nunca inventar organización comodín. |
| D-07 | No hay cursor ni estado durable del proceso analítico | Un reinicio puede omitir o repetir trabajo | Añadir estado por tarea, instalación y origen; avance transaccional junto al resultado. |
| D-08 | seriales, UUID y claves textuales heredan una colación lingüística | Identidad técnica puede no seguir comparación exacta esperada | Normalizar serial/UUID y definir colación ASCII binaria en claves técnicas; detectar conflictos existentes antes de alterar. |
| D-09 | alertas.dedup_key no incluye origen en la restricción única | Episodios reales y simulados pueden colisionar | Unicidad (instalacion_id, origen, dedup_key), clave construida desde regla, objetivo y episodio. |
| D-10 | tarifas y empresas_agua son globales; RF-22 permite configurar tarifas por organización | Un administrador podría alterar cálculos de otras organizaciones | P1: catálogo publicado por equipo técnico, selección por contrato; si se requiere edición propia, diseñar tarifas privadas por organización antes de exponerla. |

D-10 requiere ajustar la matriz o ampliar el modelo; no se considera resuelto silenciosamente. No afecta al núcleo P0. D-03 depende de confirmar el flujo de activación, aunque el diseño queda preparado.

## 4. Entidades nuevas propuestas para P0

Convenciones: PK significa clave primaria; UQ unicidad; FK clave foránea; ? campo nullable. IDs numéricos usan BIGINT UNSIGNED salvo indicación. Fechas operativas DATETIME(3) UTC. Hashes de tokens aleatorios usan BINARY(32), calculados en servidor; tokens en claro nunca se guardan. Las especificaciones son de diseño y aún no están en el SQL.

### 4.1 sesiones_usuario

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| id | CHAR(36) ASCII binario, PK | sid aleatorio incluido en JWT. |
| usuario_id | BIGINT UNSIGNED, FK usuarios | Dueño de la sesión. |
| cliente | ENUM('web','android') | Plataforma de origen. |
| creada_en, expira_en | DATETIME(3), obligatorios | Inicio y vencimiento absoluto. |
| revocada_en | DATETIME(3)? | Inhabilitación inmediata. |

CHECK expira_en > creada_en y revocada_en NULL o >= creada_en. Índice (usuario_id, revocada_en, expira_en). Cuenta inactiva también invalida acceso. La API consulta usuario, sesión y membresía vigentes; no confía en roles antiguos del JWT.

### 4.2 renovaciones_sesion

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| id | BIGINT UNSIGNED, PK | Identificador interno. |
| sesion_id | CHAR(36), FK sesiones_usuario | Familia de renovación revocable. |
| token_hash | BINARY(32), UQ | Identificador de secreto aleatorio de alta entropía. |
| emitida_en, expira_en | DATETIME(3) | Validez del token. |
| consumida_en | DATETIME(3)? | Permite detectar reutilización. |

Bloquear sesión durante renovación; consumir token e insertar sucesor en una transacción. Guardar tokens consumidos hasta expirar la familia, para detectar reutilización. Expiración del token no supera la sesión. Índice (sesion_id, consumida_en). No agregar otra tabla de familias: la sesión cumple esa función.

### 4.3 desafios_cuenta

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| id | BIGINT UNSIGNED, PK | Identificador. |
| usuario_id | BIGINT UNSIGNED, FK usuarios | Destinatario. |
| proposito | ENUM('verificar_email','recuperar_password') | Evita usar recuperación como verificación implícita. |
| email_destino | VARCHAR(254) | Correo normalizado al emitir. |
| token_hash | BINARY(32), UQ | Token enviado por canal confiable. |
| creado_en, expira_en | DATETIME(3) | Caducidad. |
| consumido_en, revocado_en | DATETIME(3)? | Uso único e invalidación. |

Índice (usuario_id, proposito, expira_en). Validar correo actual contra destinatario antes de consumir; token de un propósito no vale para otro. Recuperación invalida sesiones en la misma transacción del cambio de contraseña. No introducir tabla independiente para cada propósito.

### 4.4 invitaciones_organizacion

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| id | BIGINT UNSIGNED, PK | Identificador. |
| organizacion_id, rol_id | BIGINT UNSIGNED, FK respectivas | Alcance y rol ofrecido. |
| invitado_por | BIGINT UNSIGNED, FK usuarios | Emisor autorizado al crear. |
| email_destino | VARCHAR(254) | Cuenta destinataria normalizada. |
| token_hash | BINARY(32), UQ | Aceptación de un solo uso. |
| creada_en, expira_en | DATETIME(3) | Vigencia. |
| aceptada_en, revocada_en | DATETIME(3)? | Finalización, mutuamente excluyentes. |
| aceptada_por | BIGINT UNSIGNED?, FK usuarios | Cuenta que aceptó. |

CHECK aceptada_en y aceptada_por presentes juntos; aceptación y revocación no simultáneas. Índice (organizacion_id, email_destino, expira_en). Al aceptar: comprobar correo verificado, token vigente, organización activa y permiso vigente del emisor; bloquear invitación y membresía. Una membresía activa existente no cambia de rol por aceptar otra invitación. Reenvío revoca la anterior bajo bloqueo de la organización.

### 4.5 equipos_provisionados

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| uid | VARCHAR(80) ASCII binario, PK | Serial canónica. |
| origen | ENUM('real','simulado') | Procedencia inmutable. |
| credencial_ref | VARCHAR(255) | Referencia protegida de comunicación. |
| firmware | VARCHAR(40) | Versión aprovisionada. |
| creado_en | DATETIME(3) | Alta técnica. |
| revocado_en | DATETIME(3)? | Impedir reclamación/uso. |

Proponer UQ(uid, origen) y FK desde dispositivos_iot(uid, origen) al inventario para mantener serial y procedencia. La credencial_ref/firmware del inventario son datos de provisionamiento; los del dispositivo son su estado operativo y pueden rotar/actualizarse. No duplicar propietario en inventario: se obtiene desde dispositivo operativo → instalación → organización. No asignar una instalación temporal a equipos sin dueño.

### 4.6 activaciones_equipo

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| id | BIGINT UNSIGNED, PK | Identificador. |
| equipo_uid | VARCHAR(80) ASCII binario, FK equipos_provisionados | Equipo reclamable. |
| token_hash | BINARY(32), UQ | Activación aleatoria de alta entropía. |
| creada_en, expira_en | DATETIME(3) | Vigencia. |
| consumida_en, revocada_en | DATETIME(3)? | Uso y revocación excluyentes. |
| consumida_por | BIGINT UNSIGNED?, FK usuarios | Reclamante auditado. |

Índice (equipo_uid, expira_en). Consumo y usuario presentes juntos. Bloquear inventario para emitir/reemplazar/consumir: solo una activación vigente por equipo en el servicio. Reclamar crea dispositivo operativo y consume activación en el mismo commit; UID único impide dos dispositivos para la misma serial. Un secreto de pocos dígitos requeriría otra protección: esta propuesta asume token largo entregado con el equipo.

### 4.7 estado_procesamiento

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| tarea | VARCHAR(60) ASCII binario | Tipo de proceso. |
| instalacion_id | BIGINT UNSIGNED, FK instalaciones | Ámbito independiente. |
| origen | ENUM('real','simulado') | Separación del trabajo. |
| cursor_json | JSON | Marca de progreso y ventana/reprocesamiento según contrato. |
| version_proceso | VARCHAR(40) | Transformación ejecutada. |
| actualizado_en | DATETIME(3) | Último avance persistido. |

PK(tarea, instalacion_id, origen). El cursor no se interpreta como FK polimórfica. No usar simplemente MAX(id) como garantía de consumo completo: orden de asignación de IDs no garantiza orden de commit. Servicio debe reprocesar ventanas y registrar/reconciliar atrasos; el protocolo concreto se prueba en el hito 5/12 antes de prometer ausencia de omisiones. Una instancia analítica inicial; resultados idempotentes y cursor confirmados juntos.

### 4.8 limites_intentos

| Campo propuesto | Tipo y regla | Propósito |
| --- | --- | --- |
| clave_hash | BINARY(32), PK | HMAC de ámbito y sujeto/IP, sin almacenar correo o IP en claro. |
| ventana_inicio | DATETIME(3) | Ventana activa. |
| intentos | INT UNSIGNED | Contador atómico. |
| bloqueado_hasta | DATETIME(3)? | Enfriamiento temporal. |
| expira_en | DATETIME(3) | Limpieza de registros caducados. |

Índice expira_en. El contrato del HMAC incluye operación y tipo de sujeto para no mezclar login/activación. Actualización atómica, purga periódica y secreto HMAC protegido. No guardar cada intento como nueva fila ni crear una tabla por plataforma.

## 5. Cambios sobre tablas existentes

| Tabla | Cambio propuesto | Regla de transición |
| --- | --- | --- |
| usuarios | email_verificado_en DATETIME(3) NULL | Usuarios existentes permanecen sin verificar hasta completar prueba. |
| dispositivos_iot | Serial ASCII canónica y FK de inventario descrita arriba | Inventariar registros actuales antes de activar FK; no emitir códigos para dispositivos ya vinculados. |
| mensajes_iot | capturado_en nullable; CHECK reloj_valido implica capturado_en no NULL | Conservar tiempos existentes; no inventar fechas al importar. |
| mediciones | capturado_en nullable cuando lectura no puede fecharse | El backend comprueba coherencia con sobre; timestamp NULL excluido de series temporales hasta resolverlo. |
| alertas | tipo VARCHAR(50), origen ENUM, dispositivo_id/punto_id opcionales, evidencia_json JSON versionado | FK compuestas con instalacion_id. Exigir objetivo en reglas que lo necesiten. Migrar origen desde evidencia verificable; detener ante ambigüedad. |
| alertas | UQ(instalacion_id, origen, dedup_key) | Revisar claves previas y colisiones antes de reemplazar restricción. |
| auditoria | organizacion_id nullable y actor_servicio VARCHAR(80) nullable | Para acciones humanas, usuario_id; para servicio, actor_servicio explícito. Migrar filas antiguas de actor desconocido a etiqueta histórica, sin inventar identidad. |

La tabla auditoria existente sirve para transiciones de alerta: detalle_json debe exigir estado_anterior, estado_nuevo, motivo y versión; acción, actor y fecha ya tienen columnas. Actualización de alerta y evento de auditoría se confirman juntos. Para el MVP no hace falta otra tabla de historial redundante. Las consultas de operadores se limitan al historial de alertas autorizado, no a toda la auditoría administrativa.

Notificaciones web/móvil internas se conservan. Si se activa entrega externa, ampliar con próximo intento, bloqueo temporal de trabajo y error saneado antes de implementar un emisor con reintentos. Estas columnas P1 no son necesarias para mostrar una alerta almacenada en la aplicación.

## 6. Integridad: base de datos frente a servicios

| Regla | Garantía SQL | Responsabilidad del servicio |
| --- | --- | --- |
| Pertenencia a instalación | FK compuestas de sensores/puntos/dispositivos y otros recursos | Verificar permisos actuales del actor y estado activo. |
| Una membresía por organización | PK(usuario_id, organizacion_id) | Conservar un administrador activo bajo bloqueo de organización. |
| Medición y sensor del mismo equipo | FK compuestas desde mediciones | Tipo de sensor/magnitud, rango calibrado y calidad del reloj. |
| Procedencia del mensaje | FK dispositivo/origen | Origen inmutable y transformación sin mezclar fuentes. |
| Duplicados IoT | UQ(dispositivo, boot_id, secuencia) | Comparar contenido; conflicto distinto no recibe confirmación de duplicado válido. |
| Calibración y tarifas | Fechas finales mayores a iniciales | No solapar intervalos: bloquear sensor o ámbito tarifario al modificar. |
| Configuración vigente | UQ(instalacion, version) | Elegir mayor vigente_desde <= instante; prohibir empates de vigencia o añadir UQ correspondiente. |
| Alertas y modelos | FK de objetivo/instalación cuando existen | Validar origen y ámbito del modelo, y origen consistente de anomalia/prediccion relacionadas. |
| Estado de alerta | CHECK estado/cerrada_en | Transiciones permitidas, actor y auditoría atómica. |
| Tarifas y control | Relaciones y checks locales existentes | Punto facturable de suministro; acción compatible con actuador; autorización e interbloqueos. |

Las referencias a usuarios en configuraciones, revisiones y control conservan autoría histórica aunque su membresía cambie. Una FK de usuario no constituye permiso: el servicio verifica la membresía al actuar. La base no garantiza autorización por sí sola.

## 7. Normalización, históricos y JSON

- Mantener nombres españoles existentes y unidades explícitas. Seriales canónicas: ASCII, sin espacios y mayúsculas; UUID canónicos en minúsculas. Auditar colisiones antes de normalizar datos existentes.
- Fechas UTC y calendario America/Lima en consultas. NULL significa desconocido/no aplicable; nunca usar cero o fecha ficticia para ocultar falta de dato.
- DOUBLE en lectura/estimación es aproximado; DECIMAL se conserva para volúmenes agregados y cálculos monetarios. Tolerancias se fijan según calibración.
- No mover un sensor con histórico a otro punto ni un dispositivo a otra organización mediante simple UPDATE. Historial y privacidad requieren procedimiento posterior; transferencia autónoma excluida del MVP.
- Geometría del reservorio debe quedar congelada cuando se usa para históricos, o versionarse antes de modificarla. Una edición del JSON actual no debe cambiar retroactivamente resultados sin recalcular y registrar versión.
- JSON requiere schema_version y contrato Pydantic: calibración (unidades/factores/rangos), configuración (umbrales/cadencia), evidencia (regla/objetivo/lecturas), manifiesto ML (hashes/particiones), cursor (progreso/ventana). El detalle completo se cierra en el hito 6.
- Los índices actuales cubren relaciones y consultas básicas. Evaluar índices por sensor/magnitud/fecha, punto/origen/intervalo y alertas/estado con EXPLAIN y datos representativos; no duplicar índices por intuición.
- Mantener RESTRICT y baja lógica inicialmente. La política de borrado de datos personales debe diseñarse antes del piloto; la baja lógica no equivale a eliminación.

## 8. Plan de migraciones del hito 5

| Versión propuesta | Contenido | Verificación previa |
| --- | --- | --- |
| 002 | Sesiones, renovaciones, desafíos, invitaciones, correo verificado y límites de intentos | Definir verificación/recuperación; inventario de cuentas existentes. |
| 003 | Provisionamiento, activaciones y seriales/FK | Confirmar activación; detectar seriales no ASCII/colisiones; poblar inventario desde dispositivos actuales. |
| 004 | Timestamps desconocidos, contexto/origen de alertas, auditoría y estado analítico | Examinar alertas antiguas y actores; detener si no hay evidencia para completar campos obligatorios. |

Total objetivo si se aplican las ocho tablas propuestas: 39 tablas, incluidas las 31 actuales. Son entidades justificadas por requisitos; P1 no añade tablas en esta propuesta.

Las migraciones no supondrán una base vacía ni introducirán datos ficticios como reales. Cada una tendrá precondiciones, comprobación posterior, recuperación y registro de versión solo tras éxito. Aplicación secuencial; el SQL 001 no se sobrescribe. Ante un fallo parcial de DDL se inspecciona el estado antes de reintentar.

## 9. Pruebas requeridas antes de validar técnicamente

1. Instalar 001 en MySQL 8.4 vacío y comprobar 31 tablas y catálogos.
2. Aplicar migraciones sobre instalación limpia y sobre fixture con histórico identificado; verificar 39 tablas si se acepta todo el diseño.
3. Comprobar cada FK y CHECK relevante con inserciones válidas e inválidas, incluidos NULL.
4. Probar sesiones revocadas y renovación reutilizada; solicitudes posteriores deben fallar.
5. Dos clientes reclaman una misma serial simultáneamente: un único vínculo, activación consumida una vez.
6. Invitaciones caducadas, revocadas y destinatario diferente no crean membresía; cambios concurrentes no eliminan último administrador.
7. Tiempo desconocido preserva recepción sin generar agregado en fecha inventada.
8. Mensajes repetidos idénticos no duplican; misma clave con cuerpo distinto genera conflicto.
9. Alertas reales y simuladas permanecen separadas; relaciones con otra instalación fallan.
10. Cambio de estado y auditoría se revierten juntos si falla la transacción.
11. Reiniciar procesamiento con transacciones de ingesta fuera de orden: sin omisiones silenciosas y con resultados idempotentes.
12. Copia y restauración, índices bajo carga y permisos de cuenta operativa separados de migraciones.

## 10. Cierre

Se dispone de modelo actual documentado, diagramas, diccionario completo y propuesta de evolución trazable a requisitos. Se puede avanzar al hito 5 para implementar y probar las migraciones. Aprobación funcional de activación/identidad y ejecución real de MySQL siguen pendientes; no se etiqueta el esquema como validado en producción.
