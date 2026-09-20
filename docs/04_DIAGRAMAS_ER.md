# Diagramas entidad-relación — hito 4

## Modelo actual: esquema 001

Relaciones extraídas de las claves foráneas del SQL. Cada bloque agrupa tablas hijas; las tablas padre pueden repetirse para mantener legibilidad. `||` indica padre obligatorio, `|o` padre opcional y `o{` cero o más hijos. Las FK compuestas conservan la misma instalación/dispositivo según se detalla en el [diccionario](04_DICCIONARIO_DATOS.md). No representan autorización del usuario ni todas las reglas del servicio.

### Identidad e infraestructura

```mermaid
erDiagram
    organizaciones {
        string referencia "Ver diccionario de campos"
    }
    usuarios {
        string referencia "Ver diccionario de campos"
    }
    roles {
        string referencia "Ver diccionario de campos"
    }
    membresias {
        string referencia "Ver diccionario de campos"
    }
    usuarios ||--o{ membresias : "fk_membresias_1"
    organizaciones ||--o{ membresias : "fk_membresias_2"
    roles ||--o{ membresias : "fk_membresias_3"
    sectores {
        string referencia "Ver diccionario de campos"
    }
    instalaciones {
        string referencia "Ver diccionario de campos"
    }
    organizaciones ||--o{ instalaciones : "fk_instalaciones_1"
    sectores ||--o{ instalaciones : "fk_instalaciones_2"
    reservorios {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ reservorios : "fk_reservorios_1"
    puntos_medicion {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ puntos_medicion : "fk_puntos_medicion_1"
    reservorios |o--o{ puntos_medicion : "fk_puntos_medicion_2"
    dispositivos_iot {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ dispositivos_iot : "fk_dispositivos_iot_1"
    sensores {
        string referencia "Ver diccionario de campos"
    }
    dispositivos_iot ||--o{ sensores : "fk_sensores_1"
    puntos_medicion ||--o{ sensores : "fk_sensores_2"
    calibraciones_sensor {
        string referencia "Ver diccionario de campos"
    }
    sensores ||--o{ calibraciones_sensor : "fk_calibraciones_sensor_1"
```

### Telemetría y control

```mermaid
erDiagram
    mensajes_iot {
        string referencia "Ver diccionario de campos"
    }
    dispositivos_iot ||--o{ mensajes_iot : "fk_mensajes_iot_1"
    dispositivos_iot ||--o{ mensajes_iot : "fk_mensaje_origen"
    mediciones {
        string referencia "Ver diccionario de campos"
    }
    mensajes_iot ||--o{ mediciones : "fk_mediciones_1"
    sensores ||--o{ mediciones : "fk_mediciones_2"
    calibraciones_sensor |o--o{ mediciones : "fk_mediciones_3"
    actuadores {
        string referencia "Ver diccionario de campos"
    }
    dispositivos_iot ||--o{ actuadores : "fk_actuadores_1"
    reservorios |o--o{ actuadores : "fk_actuadores_2"
    estados_actuador {
        string referencia "Ver diccionario de campos"
    }
    mensajes_iot ||--o{ estados_actuador : "fk_estados_actuador_1"
    actuadores ||--o{ estados_actuador : "fk_estados_actuador_2"
    configuraciones {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ configuraciones : "fk_configuraciones_1"
    usuarios ||--o{ configuraciones : "fk_configuraciones_2"
    acciones_control {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ acciones_control : "fk_acciones_control_1"
    actuadores ||--o{ acciones_control : "fk_acciones_control_2"
    configuraciones ||--o{ acciones_control : "fk_acciones_control_3"
    usuarios |o--o{ acciones_control : "fk_acciones_control_4"
```

### Analítica, alertas y auditoría

```mermaid
erDiagram
    consumo_historico {
        string referencia "Ver diccionario de campos"
    }
    puntos_medicion ||--o{ consumo_historico : "fk_consumo_historico_1"
    modelos_ml {
        string referencia "Ver diccionario de campos"
    }
    organizaciones |o--o{ modelos_ml : "fk_modelos_ml_1"
    instalaciones |o--o{ modelos_ml : "fk_modelos_ml_2"
    patrones_consumo {
        string referencia "Ver diccionario de campos"
    }
    puntos_medicion ||--o{ patrones_consumo : "fk_patrones_consumo_1"
    predicciones {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ predicciones : "fk_predicciones_1"
    puntos_medicion |o--o{ predicciones : "fk_predicciones_2"
    reservorios |o--o{ predicciones : "fk_predicciones_3"
    modelos_ml |o--o{ predicciones : "fk_predicciones_4"
    anomalias {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ anomalias : "fk_anomalias_1"
    puntos_medicion |o--o{ anomalias : "fk_anomalias_2"
    modelos_ml |o--o{ anomalias : "fk_anomalias_3"
    usuarios |o--o{ anomalias : "fk_anomalias_4"
    alertas {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ alertas : "fk_alertas_1"
    anomalias |o--o{ alertas : "fk_alertas_2"
    predicciones |o--o{ alertas : "fk_alertas_3"
    notificaciones {
        string referencia "Ver diccionario de campos"
    }
    alertas ||--o{ notificaciones : "fk_notificaciones_1"
    usuarios ||--o{ notificaciones : "fk_notificaciones_2"
    auditoria {
        string referencia "Ver diccionario de campos"
    }
    organizaciones ||--o{ auditoria : "fk_auditoria_1"
    usuarios |o--o{ auditoria : "fk_auditoria_2"
```

### Tarifas y versiones

```mermaid
erDiagram
    empresas_agua {
        string referencia "Ver diccionario de campos"
    }
    tarifas {
        string referencia "Ver diccionario de campos"
    }
    empresas_agua ||--o{ tarifas : "fk_tarifas_1"
    tarifa_tramos {
        string referencia "Ver diccionario de campos"
    }
    tarifas ||--o{ tarifa_tramos : "fk_tarifa_tramos_1"
    contratos_agua {
        string referencia "Ver diccionario de campos"
    }
    instalaciones ||--o{ contratos_agua : "fk_contratos_agua_1"
    empresas_agua ||--o{ contratos_agua : "fk_contratos_agua_2"
    puntos_medicion ||--o{ contratos_agua : "fk_contratos_agua_3"
    costos_estimados {
        string referencia "Ver diccionario de campos"
    }
    contratos_agua ||--o{ costos_estimados : "fk_costos_estimados_1"
    esquema_versiones {
        string referencia "Ver diccionario de campos"
    }
```

## Ampliaciones propuestas, aún no presentes en SQL

Las ocho entidades nuevas se distinguen con el sufijo `_NUEVA` solo en este diagrama; sus nombres físicos propuestos se encuentran en el [modelo](04_MODELO_DATOS.md). Las relaciones existentes se omiten aquí. La relación inventario/dispositivo es opcional uno a uno antes de reclamar.

```mermaid
erDiagram
    usuarios ||--o{ sesiones_usuario_NUEVA : tiene
    sesiones_usuario_NUEVA ||--o{ renovaciones_sesion_NUEVA : rota
    usuarios ||--o{ desafios_cuenta_NUEVA : verifica
    organizaciones ||--o{ invitaciones_organizacion_NUEVA : invita
    roles ||--o{ invitaciones_organizacion_NUEVA : ofrece
    usuarios ||--o{ invitaciones_organizacion_NUEVA : emite
    usuarios |o--o{ invitaciones_organizacion_NUEVA : acepta
    equipos_provisionados_NUEVA ||--o| dispositivos_iot : vincula
    equipos_provisionados_NUEVA ||--o{ activaciones_equipo_NUEVA : emite
    usuarios |o--o{ activaciones_equipo_NUEVA : consume
    instalaciones ||--o{ estado_procesamiento_NUEVA : progreso
    limites_intentos_NUEVA {
        binary clave_hash PK
        datetime ventana_inicio
        int intentos
    }
```

Los bloques usan un atributo descriptivo `referencia` para navegación visual; ese atributo no existe en el SQL. El diccionario es la referencia de campos reales. Diagramas en Mermaid editables; no se han renderizado como imágenes en este hito.
