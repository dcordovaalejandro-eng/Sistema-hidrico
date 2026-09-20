# Diccionario de datos — esquema 001

Generado del SQL local durante el hito 4. Describe el esquema existente, no las ampliaciones propuestas. Incluye tipo, nulabilidad, valores por defecto, comentarios, claves y restricciones declaradas. Las validaciones del backend no están implícitas en este listado.

Fuente: [001_esquema_inicial.sql](../database/001_esquema_inicial.sql). Complemento: [revisión del modelo](04_MODELO_DATOS.md).

## organizaciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `nombre` | `VARCHAR(160) NOT NULL` | Nombre de la organización o grupo familiar. |
| `tipo` | `ENUM('hogar','empresa','institucion') NOT NULL` | Tipo de titular. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Baja lógica. |
| `creado_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Alta en UTC. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
```

## usuarios

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `nombre` | `VARCHAR(160) NOT NULL` | Nombre visible. |
| `email` | `VARCHAR(254) NOT NULL` | Correo normalizado. |
| `password_hash` | `VARCHAR(255) NOT NULL` | Hash Argon2id; nunca contraseña en texto. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Acceso habilitado. |
| `creado_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Alta UTC. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_usuarios_1` (`email`)
```

## roles

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `codigo` | `VARCHAR(40) NOT NULL` | administrador, operador, analista o lector. |
| `descripcion` | `VARCHAR(255) NOT NULL` | Alcance funcional. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_roles_1` (`codigo`)
```

## membresias

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `usuario_id` | `BIGINT UNSIGNED NOT NULL` | Persona autorizada. |
| `organizacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito de acceso. |
| `rol_id` | `BIGINT UNSIGNED NOT NULL` | Rol asignado. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Membresía vigente. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`usuario_id`, `organizacion_id`)
CONSTRAINT `fk_membresias_1` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_membresias_2` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_membresias_3` FOREIGN KEY (`rol_id`) REFERENCES `roles` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
```

## sectores

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `codigo` | `VARCHAR(40) NOT NULL` | vivienda, hospital, lavadero, industria, etc. |
| `nombre` | `VARCHAR(100) NOT NULL` | Nombre descriptivo. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_sectores_1` (`codigo`)
```

## instalaciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `organizacion_id` | `BIGINT UNSIGNED NOT NULL` | Titular de la instalación. |
| `sector_id` | `BIGINT UNSIGNED NOT NULL` | Sector de actividad. |
| `nombre` | `VARCHAR(160) NOT NULL` | Nombre de sede o vivienda. |
| `zona_horaria` | `VARCHAR(64) NOT NULL DEFAULT 'America/Lima'` | Calendario de agregación local. |
| `contexto_json` | `JSON NULL` | Horarios, turnos y capacidad agregada; sin datos personales de pacientes. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Baja lógica. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_instalaciones_1` (`id`, `organizacion_id`)
CONSTRAINT `fk_instalaciones_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_instalaciones_2` FOREIGN KEY (`sector_id`) REFERENCES `sectores` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
```

## reservorios

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Instalación propietaria. |
| `nombre` | `VARCHAR(100) NOT NULL` | Nombre del depósito. |
| `capacidad_l` | `DECIMAL(14,3) NOT NULL` | Capacidad útil en litros. |
| `altura_util_cm` | `DECIMAL(10,3) NOT NULL` | Altura calibrada. |
| `geometria_json` | `JSON NOT NULL` | Curva nivel-volumen y versión de calibración. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Baja lógica. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_reservorios_1` (`id`, `instalacion_id`)
CONSTRAINT `fk_reservorios_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_reservorios_1` CHECK (capacidad_l > 0)
CONSTRAINT `ck_reservorios_2` CHECK (altura_util_cm > 0)
```

## puntos_medicion

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Instalación propietaria. |
| `reservorio_id` | `BIGINT UNSIGNED NULL` | Depósito relacionado; NULL para acometida general. |
| `nombre` | `VARCHAR(120) NOT NULL` | Ubicación del punto. |
| `funcion` | `ENUM('suministro','entrada_reservorio','salida_reservorio','consumo_directo','nivel') NOT NULL` | Papel hidráulico. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Punto vigente. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_puntos_medicion_1` (`id`, `instalacion_id`)
CONSTRAINT `fk_puntos_medicion_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_puntos_medicion_2` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_punto_reservorio` CHECK (funcion NOT IN ('entrada_reservorio','salida_reservorio','nivel') OR reservorio_id IS NOT NULL)
```

## dispositivos_iot

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Instalación propietaria. |
| `uid` | `VARCHAR(80) NOT NULL` | Identificador público inmutable. |
| `credencial_ref` | `VARCHAR(255) NOT NULL` | Referencia al certificado o secreto protegido. |
| `firmware` | `VARCHAR(40) NOT NULL` | Versión instalada. |
| `ultima_comunicacion` | `DATETIME(3) NULL` | Último mensaje aceptado. |
| `estado` | `ENUM('alta','activo','sin_conexion','revocado') NOT NULL DEFAULT 'alta'` | Estado operativo. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia inmutable; usar dispositivos separados para simulación. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_dispositivos_iot_1` (`uid`)
UNIQUE KEY `uq_dispositivos_iot_2` (`id`, `instalacion_id`)
CONSTRAINT `fk_dispositivos_iot_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
UNIQUE KEY `uq_dispositivo_origen` (`id`, `origen`)
```

## sensores

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Campo de integridad del ámbito. |
| `dispositivo_id` | `BIGINT UNSIGNED NOT NULL` | ESP32 responsable. |
| `punto_id` | `BIGINT UNSIGNED NOT NULL` | Punto observado. |
| `canal` | `VARCHAR(40) NOT NULL` | Canal lógico del dispositivo. |
| `tipo` | `ENUM('caudal','nivel','presion') NOT NULL` | Magnitudes permitidas según tipo. |
| `modelo` | `VARCHAR(100) NULL` | Modelo del fabricante. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Vigencia del sensor. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_sensores_1` (`dispositivo_id`, `canal`)
UNIQUE KEY `uq_sensores_2` (`id`, `dispositivo_id`)
CONSTRAINT `fk_sensores_1` FOREIGN KEY (`dispositivo_id`, `instalacion_id`) REFERENCES `dispositivos_iot` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_sensores_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
```

## calibraciones_sensor

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador de versión. |
| `sensor_id` | `BIGINT UNSIGNED NOT NULL` | Sensor calibrado. |
| `version` | `INT UNSIGNED NOT NULL` | Versión ascendente. |
| `vigente_desde` | `DATETIME(3) NOT NULL` | Inicio UTC. |
| `vigente_hasta` | `DATETIME(3) NULL` | Fin exclusivo, si corresponde. |
| `parametros_json` | `JSON NOT NULL` | Factor pulsos por litro, offsets, rango válido e incertidumbre. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_calibraciones_sensor_1` (`sensor_id`, `version`)
UNIQUE KEY `uq_calibraciones_sensor_2` (`id`, `sensor_id`)
CONSTRAINT `fk_calibraciones_sensor_1` FOREIGN KEY (`sensor_id`) REFERENCES `sensores` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_calibraciones_sensor_1` CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde)
CONSTRAINT `ck_calibracion_version` CHECK (version > 0)
```

## actuadores

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito físico. |
| `dispositivo_id` | `BIGINT UNSIGNED NOT NULL` | Controlador local. |
| `reservorio_id` | `BIGINT UNSIGNED NULL` | Depósito asociado. |
| `canal` | `VARCHAR(40) NOT NULL` | Canal lógico. |
| `tipo` | `ENUM('bomba','valvula') NOT NULL` | Tipo de actuador. |
| `estado_seguro` | `ENUM('apagado','abierto','cerrado') NOT NULL` | Definido por evaluación del proceso. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Control habilitable. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_actuadores_1` (`dispositivo_id`, `canal`)
UNIQUE KEY `uq_actuadores_2` (`id`, `dispositivo_id`)
UNIQUE KEY `uq_actuadores_3` (`id`, `instalacion_id`)
CONSTRAINT `fk_actuadores_1` FOREIGN KEY (`dispositivo_id`, `instalacion_id`) REFERENCES `dispositivos_iot` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_actuadores_2` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_actuador_seguro` CHECK ((tipo = 'bomba' AND estado_seguro = 'apagado') OR (tipo = 'valvula' AND estado_seguro IN ('abierto','cerrado')))
```

## mensajes_iot

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `dispositivo_id` | `BIGINT UNSIGNED NOT NULL` | Identidad autenticada. |
| `boot_id` | `CHAR(36) NOT NULL` | UUID de arranque. |
| `secuencia` | `BIGINT UNSIGNED NOT NULL` | Secuencia creciente por arranque. |
| `capturado_en` | `DATETIME(3) NOT NULL` | Tiempo del ESP32. |
| `recibido_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Tiempo del servidor. |
| `schema_version` | `SMALLINT UNSIGNED NOT NULL` | Versión del contrato JSON. |
| `tipo` | `ENUM('telemetria','estado','evento','ack') NOT NULL` | Tipo del sobre. |
| `reloj_valido` | `BOOLEAN NOT NULL` | Sincronización verificada. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia explícita. |
| `cuerpo_json` | `JSON NOT NULL` | Mensaje original sin secretos. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_mensajes_iot_1` (`dispositivo_id`, `boot_id`, `secuencia`)
UNIQUE KEY `uq_mensajes_iot_2` (`id`, `dispositivo_id`)
KEY `ix_mensajes_iot_1` (`recibido_en`)
CONSTRAINT `fk_mensajes_iot_1` FOREIGN KEY (`dispositivo_id`) REFERENCES `dispositivos_iot` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_mensaje_origen` FOREIGN KEY (`dispositivo_id`, `origen`) REFERENCES `dispositivos_iot` (`id`, `origen`) ON DELETE RESTRICT ON UPDATE RESTRICT
KEY `ix_mensajes_dispositivo_fecha` (`dispositivo_id`, `capturado_en`)
```

## mediciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `mensaje_id` | `BIGINT UNSIGNED NOT NULL` | Sobre original. |
| `dispositivo_id` | `BIGINT UNSIGNED NOT NULL` | Refuerzo de integridad del origen. |
| `sensor_id` | `BIGINT UNSIGNED NOT NULL` | Sensor físico. |
| `calibracion_id` | `BIGINT UNSIGNED NULL` | Versión aplicada. |
| `capturado_en` | `DATETIME(3) NOT NULL` | Instante de la lectura. |
| `magnitud` | `ENUM('caudal_lmin','contador_l','nivel_cm','presion_kpa') NOT NULL` | Nombre que fija la unidad canónica. |
| `valor` | `DOUBLE NULL` | NULL cuando no existe lectura utilizable. |
| `calidad` | `ENUM('valida','sospechosa','invalida','sin_dato') NOT NULL` | Calidad preservada. |
| `error_codigo` | `VARCHAR(50) NULL` | Motivo del fallo. |
| `contador_epoch` | `INT UNSIGNED NULL` | Época independiente ante reinicio del totalizador. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_mediciones_1` (`mensaje_id`, `sensor_id`, `magnitud`)
KEY `ix_mediciones_1` (`sensor_id`, `magnitud`, `capturado_en`)
CONSTRAINT `fk_mediciones_1` FOREIGN KEY (`mensaje_id`, `dispositivo_id`) REFERENCES `mensajes_iot` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_mediciones_2` FOREIGN KEY (`sensor_id`, `dispositivo_id`) REFERENCES `sensores` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_mediciones_3` FOREIGN KEY (`calibracion_id`, `sensor_id`) REFERENCES `calibraciones_sensor` (`id`, `sensor_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_mediciones_1` CHECK (calidad NOT IN ('valida','sospechosa') OR valor IS NOT NULL)
CONSTRAINT `ck_medicion_sin_dato` CHECK (calidad <> 'sin_dato' OR valor IS NULL)
CONSTRAINT `ck_medicion_error` CHECK (calidad NOT IN ('invalida','sin_dato') OR error_codigo IS NOT NULL)
CONSTRAINT `ck_medicion_contador` CHECK ((magnitud = 'contador_l' AND contador_epoch IS NOT NULL) OR (magnitud <> 'contador_l' AND contador_epoch IS NULL))
CONSTRAINT `ck_medicion_rango` CHECK (calidad NOT IN ('valida','sospechosa') OR valor >= 0)
```

## estados_actuador

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `mensaje_id` | `BIGINT UNSIGNED NOT NULL` | Sobre original. |
| `dispositivo_id` | `BIGINT UNSIGNED NOT NULL` | Controlador. |
| `actuador_id` | `BIGINT UNSIGNED NOT NULL` | Actuador reportado. |
| `capturado_en` | `DATETIME(3) NOT NULL` | Instante observado. |
| `estado` | `ENUM('encendido','apagado','abierto','cerrado','desconocido') NOT NULL` | Estado real si hay retroalimentación. |
| `fuente` | `ENUM('retroalimentacion','salida_logica') NOT NULL` | Distingue confirmación física de señal de mando. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_estados_actuador_1` (`mensaje_id`, `actuador_id`)
KEY `ix_estados_actuador_1` (`actuador_id`, `capturado_en`)
CONSTRAINT `fk_estados_actuador_1` FOREIGN KEY (`mensaje_id`, `dispositivo_id`) REFERENCES `mensajes_iot` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_estados_actuador_2` FOREIGN KEY (`actuador_id`, `dispositivo_id`) REFERENCES `actuadores` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
```

## consumo_historico

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `punto_id` | `BIGINT UNSIGNED NOT NULL` | Frontera de medición. |
| `inicio_utc` | `DATETIME(3) NOT NULL` | Inicio inclusivo. |
| `fin_utc` | `DATETIME(3) NOT NULL` | Fin exclusivo. |
| `granularidad` | `ENUM('minuto','hora','dia') NOT NULL` | Nivel de agregación. |
| `volumen_l` | `DECIMAL(16,3) NULL` | Volumen medido o reconstruido; NULL si no calculable. |
| `cobertura` | `DECIMAL(5,4) NOT NULL` | Fracción temporal válida de 0 a 1. |
| `calidad` | `ENUM('completo','parcial','estimado','invalido') NOT NULL` | Fiabilidad del agregado. |
| `metodo` | `ENUM('totalizador','integracion','agregacion','estimacion') NOT NULL` | Procedimiento de cálculo. |
| `version_calculo` | `VARCHAR(40) NOT NULL` | Versión de transformación. |
| `actualizado_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3)` | Último recálculo. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia de los datos utilizados; no mezclar orígenes. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_consumo_historico_1` (`punto_id`, `origen`, `granularidad`, `inicio_utc`)
CONSTRAINT `fk_consumo_historico_1` FOREIGN KEY (`punto_id`) REFERENCES `puntos_medicion` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_consumo_historico_1` CHECK (fin_utc > inicio_utc)
CONSTRAINT `ck_consumo_historico_2` CHECK (cobertura BETWEEN 0 AND 1)
CONSTRAINT `ck_consumo_historico_3` CHECK (volumen_l IS NULL OR volumen_l >= 0)
CONSTRAINT `ck_consumo_utilizable` CHECK (calidad = 'invalido' OR volumen_l IS NOT NULL)
```

## configuraciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito de la configuración. |
| `version` | `INT UNSIGNED NOT NULL` | Versión ascendente. |
| `vigente_desde` | `DATETIME(3) NOT NULL` | Inicio de vigencia. |
| `parametros_json` | `JSON NOT NULL` | Cadencias, límites por reservorio y actuador, horarios y umbrales. |
| `creado_por` | `BIGINT UNSIGNED NOT NULL` | Usuario responsable. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_configuraciones_1` (`instalacion_id`, `version`)
UNIQUE KEY `uq_configuraciones_2` (`id`, `instalacion_id`)
CONSTRAINT `fk_configuraciones_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_configuraciones_2` FOREIGN KEY (`creado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_configuracion_version` CHECK (version > 0)
```

## modelos_ml

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador de versión. |
| `organizacion_id` | `BIGINT UNSIGNED NULL` | NULL en modelo global autorizado. |
| `instalacion_id` | `BIGINT UNSIGNED NULL` | NULL si se comparte en su ámbito. |
| `nombre` | `VARCHAR(100) NOT NULL` | Nombre lógico. |
| `version` | `VARCHAR(60) NOT NULL` | Versión globalmente única para el nombre. |
| `objetivo` | `ENUM('consumo','anomalias') NOT NULL` | Tarea de aprendizaje. |
| `algoritmo` | `VARCHAR(80) NOT NULL` | Familia y configuración. |
| `entrenado_hasta` | `DATETIME(3) NOT NULL` | Último dato elegible. |
| `artefacto_uri` | `VARCHAR(500) NOT NULL` | Ruta protegida del modelo. |
| `manifest_json` | `JSON NOT NULL` | Hash de dataset, variables, dependencias y particiones. |
| `metricas_json` | `JSON NULL` | Métricas por horizonte, sector y partición. |
| `estado` | `ENUM('candidato','activo','retirado') NOT NULL` | Ciclo de despliegue. |
| `origen_entrenamiento` | `ENUM('real','simulado','mixto') NOT NULL` | Procedencia del dataset de entrenamiento. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_modelos_ml_1` (`nombre`, `version`)
CONSTRAINT `fk_modelos_ml_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_modelos_ml_2` FOREIGN KEY (`instalacion_id`, `organizacion_id`) REFERENCES `instalaciones` (`id`, `organizacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_modelos_ml_1` CHECK (instalacion_id IS NULL OR organizacion_id IS NOT NULL)
```

## patrones_consumo

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `punto_id` | `BIGINT UNSIGNED NOT NULL` | Punto perfilado. |
| `version` | `INT UNSIGNED NOT NULL` | Versión del perfil. |
| `dia_semana` | `TINYINT UNSIGNED NOT NULL` | 0 lunes a 6 domingo, hora local. |
| `hora` | `TINYINT UNSIGNED NOT NULL` | 0 a 23. |
| `p10_l` | `DOUBLE NOT NULL` | Percentil 10 horario. |
| `mediana_l` | `DOUBLE NOT NULL` | Mediana de referencia. |
| `p90_l` | `DOUBLE NOT NULL` | Percentil 90 horario. |
| `n_observaciones` | `INT UNSIGNED NOT NULL` | Soporte del perfil. |
| `aprendido_hasta` | `DATETIME(3) NOT NULL` | Fin de los datos utilizados. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia de los datos utilizados; no mezclar orígenes. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_patrones_consumo_1` (`punto_id`, `origen`, `version`, `dia_semana`, `hora`)
CONSTRAINT `fk_patrones_consumo_1` FOREIGN KEY (`punto_id`) REFERENCES `puntos_medicion` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_patrones_consumo_1` CHECK (dia_semana <= 6)
CONSTRAINT `ck_patrones_consumo_2` CHECK (hora <= 23)
CONSTRAINT `ck_patrones_consumo_3` CHECK (p10_l <= mediana_l AND mediana_l <= p90_l)
CONSTRAINT `ck_patrones_soporte` CHECK (p10_l >= 0 AND n_observaciones > 0)
```

## predicciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Instalación objetivo. |
| `punto_id` | `BIGINT UNSIGNED NULL` | Obligatorio en consumo. |
| `reservorio_id` | `BIGINT UNSIGNED NULL` | Obligatorio en volumen disponible. |
| `modelo_id` | `BIGINT UNSIGNED NULL` | NULL para baseline o balance físico sin ML. |
| `variable` | `ENUM('consumo_l','volumen_reservorio_l') NOT NULL` | Unidad y objetivo. |
| `emitida_en` | `DATETIME(3) NOT NULL` | Instante real de inferencia. |
| `datos_hasta` | `DATETIME(3) NOT NULL` | Último dato disponible. |
| `objetivo_inicio` | `DATETIME(3) NOT NULL` | Inicio del intervalo o instante de nivel. |
| `objetivo_fin` | `DATETIME(3) NOT NULL` | Fin exclusivo; igual a inicio para nivel puntual. |
| `estimado` | `DOUBLE NOT NULL` | Valor central. |
| `inferior` | `DOUBLE NULL` | Extremo inferior predictivo. |
| `superior` | `DOUBLE NULL` | Extremo superior predictivo. |
| `cobertura_nominal` | `DECIMAL(5,4) NULL` | Nivel del intervalo si está calibrado. |
| `escenario_json` | `JSON NOT NULL` | Plan de llenado, versión de features y supuestos. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia de los datos utilizados; no mezclar orígenes. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_predicciones_1` (`id`, `instalacion_id`)
KEY `ix_predicciones_1` (`instalacion_id`, `variable`, `emitida_en`)
CONSTRAINT `fk_predicciones_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_predicciones_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_predicciones_3` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_predicciones_4` FOREIGN KEY (`modelo_id`) REFERENCES `modelos_ml` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_predicciones_1` CHECK ((variable = 'consumo_l' AND punto_id IS NOT NULL AND reservorio_id IS NULL AND objetivo_fin > objetivo_inicio) OR (variable = 'volumen_reservorio_l' AND reservorio_id IS NOT NULL AND punto_id IS NULL AND objetivo_fin = objetivo_inicio))
CONSTRAINT `ck_predicciones_2` CHECK (estimado >= 0)
CONSTRAINT `ck_predicciones_3` CHECK (datos_hasta <= emitida_en)
CONSTRAINT `ck_predicciones_4` CHECK (inferior IS NULL OR inferior <= estimado)
CONSTRAINT `ck_predicciones_5` CHECK (superior IS NULL OR superior >= estimado)
CONSTRAINT `ck_predicciones_6` CHECK (cobertura_nominal IS NULL OR cobertura_nominal BETWEEN 0 AND 1)
```

## anomalias

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito del evento. |
| `punto_id` | `BIGINT UNSIGNED NULL` | Punto involucrado. |
| `modelo_id` | `BIGINT UNSIGNED NULL` | Versión del detector, si aplica. |
| `inicio_utc` | `DATETIME(3) NOT NULL` | Inicio del evento. |
| `fin_utc` | `DATETIME(3) NULL` | Fin; NULL si continúa. |
| `tipo` | `ENUM('consumo','posible_fuga','sensor','nivel') NOT NULL` | Clasificación inicial. |
| `score_raw` | `DOUBLE NULL` | Salida original del detector. |
| `riesgo` | `DECIMAL(5,2) NULL` | Índice 0 a 100, no probabilidad. |
| `evidencia_json` | `JSON NOT NULL` | Reglas, duración, residuos, calidad y versión del índice. |
| `etiqueta` | `ENUM('pendiente','normal','fuga_confirmada','otro_evento','fallo_sensor') NOT NULL DEFAULT 'pendiente'` | Verdad de referencia tras revisión. |
| `revisado_por` | `BIGINT UNSIGNED NULL` | Responsable de etiqueta. |
| `revisado_en` | `DATETIME(3) NULL` | Fecha de etiquetado. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia de los datos utilizados; no mezclar orígenes. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_anomalias_1` (`id`, `instalacion_id`)
KEY `ix_anomalias_1` (`instalacion_id`, `inicio_utc`)
CONSTRAINT `fk_anomalias_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_anomalias_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_anomalias_3` FOREIGN KEY (`modelo_id`) REFERENCES `modelos_ml` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_anomalias_4` FOREIGN KEY (`revisado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_anomalias_1` CHECK (riesgo IS NULL OR riesgo BETWEEN 0 AND 100)
CONSTRAINT `ck_anomalias_2` CHECK (fin_utc IS NULL OR fin_utc > inicio_utc)
CONSTRAINT `ck_anomalia_revision` CHECK ((etiqueta = 'pendiente' AND revisado_por IS NULL AND revisado_en IS NULL) OR (etiqueta <> 'pendiente' AND revisado_por IS NOT NULL AND revisado_en IS NOT NULL))
```

## alertas

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito autorizado. |
| `anomalia_id` | `BIGINT UNSIGNED NULL` | Evento relacionado. |
| `prediccion_id` | `BIGINT UNSIGNED NULL` | Pronóstico relacionado. |
| `nivel` | `ENUM('informativa','preventiva','critica') NOT NULL` | Prioridad operativa. |
| `mensaje` | `VARCHAR(1000) NOT NULL` | Texto con evidencia e incertidumbre. |
| `estado` | `ENUM('abierta','reconocida','resuelta','descartada') NOT NULL DEFAULT 'abierta'` | Estado de atención. |
| `dedup_key` | `VARCHAR(191) NOT NULL` | Clave estable por episodio. |
| `creada_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Fecha UTC. |
| `cerrada_en` | `DATETIME(3) NULL` | Cierre del episodio. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_alertas_1` (`instalacion_id`, `dedup_key`)
KEY `ix_alertas_1` (`instalacion_id`, `estado`, `creada_en`)
CONSTRAINT `fk_alertas_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_alertas_2` FOREIGN KEY (`anomalia_id`, `instalacion_id`) REFERENCES `anomalias` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_alertas_3` FOREIGN KEY (`prediccion_id`, `instalacion_id`) REFERENCES `predicciones` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_alerta_cierre` CHECK ((estado IN ('abierta','reconocida') AND cerrada_en IS NULL) OR (estado IN ('resuelta','descartada') AND cerrada_en IS NOT NULL AND cerrada_en >= creada_en))
```

## notificaciones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `alerta_id` | `BIGINT UNSIGNED NOT NULL` | Alerta fuente. |
| `usuario_id` | `BIGINT UNSIGNED NOT NULL` | Destinatario autorizado al enviar. |
| `canal` | `ENUM('web','movil','email','telegram','whatsapp') NOT NULL` | Web y móvil; otros canales futuros. |
| `estado` | `ENUM('pendiente','enviada','fallida') NOT NULL DEFAULT 'pendiente'` | Estado de entrega. |
| `intentos` | `SMALLINT UNSIGNED NOT NULL DEFAULT 0` | Reintentos realizados. |
| `enviada_en` | `DATETIME(3) NULL` | Entrega al canal. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_notificaciones_1` (`alerta_id`, `usuario_id`, `canal`)
CONSTRAINT `fk_notificaciones_1` FOREIGN KEY (`alerta_id`) REFERENCES `alertas` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_notificaciones_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
KEY `ix_notificacion_usuario_estado` (`usuario_id`, `estado`, `id`)
```

## acciones_control

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito del control. |
| `actuador_id` | `BIGINT UNSIGNED NOT NULL` | Actuador destino. |
| `configuracion_id` | `BIGINT UNSIGNED NOT NULL` | Política aplicada. |
| `solicitado_por` | `BIGINT UNSIGNED NULL` | NULL para motor automático. |
| `command_id` | `CHAR(36) NOT NULL` | UUID para idempotencia. |
| `modo` | `ENUM('manual','automatico') NOT NULL` | Origen funcional. |
| `accion` | `ENUM('encender','apagar','abrir','cerrar') NOT NULL` | Acción solicitada. |
| `creada_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Instante de solicitud. |
| `expira_en` | `DATETIME(3) NOT NULL` | Caducidad de la orden. |
| `estado` | `ENUM('pendiente','publicada','aceptada','ejecutada','rechazada','expirada','desconocida') NOT NULL DEFAULT 'pendiente'` | Ciclo completo; desconocida si falta confirmación. |
| `evidencia_json` | `JSON NOT NULL` | Permisos, reglas, predicciones y resultado de interbloqueos. |
| `confirmada_en` | `DATETIME(3) NULL` | Confirmación del controlador. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_acciones_control_1` (`command_id`)
KEY `ix_acciones_control_1` (`estado`, `creada_en`)
CONSTRAINT `fk_acciones_control_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_acciones_control_2` FOREIGN KEY (`actuador_id`, `instalacion_id`) REFERENCES `actuadores` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_acciones_control_3` FOREIGN KEY (`configuracion_id`, `instalacion_id`) REFERENCES `configuraciones` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_acciones_control_4` FOREIGN KEY (`solicitado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_acciones_control_1` CHECK (expira_en > creada_en)
CONSTRAINT `ck_control_manual` CHECK (modo <> 'manual' OR solicitado_por IS NOT NULL)
KEY `ix_control_instalacion_fecha` (`instalacion_id`, `creada_en`)
```

## empresas_agua

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `nombre` | `VARCHAR(160) NOT NULL` | Empresa prestadora. |
| `fuente_url` | `VARCHAR(500) NULL` | Página oficial de consulta. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
```

## tarifas

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador de versión. |
| `empresa_id` | `BIGINT UNSIGNED NOT NULL` | Prestador. |
| `categoria` | `VARCHAR(80) NOT NULL` | Categoría facturable. |
| `vigente_desde` | `DATE NOT NULL` | Inicio inclusivo. |
| `vigente_hasta` | `DATE NULL` | Fin exclusivo. |
| `moneda` | `CHAR(3) NOT NULL DEFAULT 'PEN'` | Código monetario. |
| `cargo_fijo` | `DECIMAL(12,4) NOT NULL` | Cargo fijo por ciclo. |
| `reglas_json` | `JSON NOT NULL` | Impuestos, saneamiento, mínimos, prorrateo y redondeo aplicables. |
| `fuente_url` | `VARCHAR(500) NOT NULL` | Documento tarifario; ejemplo ficticio identificado. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_tarifas_1` (`empresa_id`, `categoria`, `vigente_desde`)
CONSTRAINT `fk_tarifas_1` FOREIGN KEY (`empresa_id`) REFERENCES `empresas_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_tarifas_1` CHECK (cargo_fijo >= 0)
CONSTRAINT `ck_tarifas_2` CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde)
```

## tarifa_tramos

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `tarifa_id` | `BIGINT UNSIGNED NOT NULL` | Versión tarifaria. |
| `desde_m3` | `DECIMAL(14,4) NOT NULL` | Límite inferior del tramo. |
| `hasta_m3` | `DECIMAL(14,4) NULL` | Límite superior; NULL sin límite. |
| `precio_m3` | `DECIMAL(12,6) NOT NULL` | Precio marginal por m³. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_tarifa_tramos_1` (`tarifa_id`, `desde_m3`)
CONSTRAINT `fk_tarifa_tramos_1` FOREIGN KEY (`tarifa_id`) REFERENCES `tarifas` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_tarifa_tramos_1` CHECK (desde_m3 >= 0)
CONSTRAINT `ck_tarifa_tramos_2` CHECK (hasta_m3 IS NULL OR hasta_m3 > desde_m3)
CONSTRAINT `ck_tarifa_tramos_3` CHECK (precio_m3 >= 0)
```

## contratos_agua

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `instalacion_id` | `BIGINT UNSIGNED NOT NULL` | Instalación contratante. |
| `empresa_id` | `BIGINT UNSIGNED NOT NULL` | Proveedor del suministro. |
| `punto_facturable_id` | `BIGINT UNSIGNED NOT NULL` | Punto con función suministro. |
| `codigo_suministro` | `VARCHAR(100) NOT NULL` | Código de contrato; acceso restringido. |
| `categoria` | `VARCHAR(80) NOT NULL` | Categoría del cliente. |
| `inicio_ciclo` | `DATE NOT NULL` | Inicio del ciclo vigente. |
| `fin_ciclo` | `DATE NOT NULL` | Fin exclusivo del ciclo vigente. |
| `activo` | `BOOLEAN NOT NULL DEFAULT TRUE` | Vigencia del contrato. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
UNIQUE KEY `uq_contratos_agua_1` (`empresa_id`, `codigo_suministro`)
CONSTRAINT `fk_contratos_agua_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_contratos_agua_2` FOREIGN KEY (`empresa_id`) REFERENCES `empresas_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_contratos_agua_3` FOREIGN KEY (`punto_facturable_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_contratos_agua_1` CHECK (fin_ciclo > inicio_ciclo)
```

## costos_estimados

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `contrato_id` | `BIGINT UNSIGNED NOT NULL` | Suministro proyectado. |
| `calculado_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Momento del cálculo. |
| `inicio_ciclo` | `DATE NOT NULL` | Ciclo preservado históricamente. |
| `fin_ciclo` | `DATE NOT NULL` | Fin exclusivo. |
| `volumen_m3` | `DECIMAL(16,4) NOT NULL` | Medido a la fecha más pronóstico restante. |
| `importe` | `DECIMAL(14,2) NOT NULL` | Estimación monetaria. |
| `inferior` | `DECIMAL(14,2) NULL` | Extremo monetario inferior. |
| `superior` | `DECIMAL(14,2) NULL` | Extremo monetario superior. |
| `detalle_json` | `JSON NOT NULL` | IDs de tarifas y predicciones, desglose, moneda, supuestos y calidad. |
| `origen` | `ENUM('real','simulado') NOT NULL` | Procedencia de los datos utilizados; no mezclar orígenes. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
KEY `ix_costos_estimados_1` (`contrato_id`, `calculado_en`)
CONSTRAINT `fk_costos_estimados_1` FOREIGN KEY (`contrato_id`) REFERENCES `contratos_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `ck_costos_estimados_1` CHECK (fin_ciclo > inicio_ciclo)
CONSTRAINT `ck_costos_estimados_2` CHECK (volumen_m3 >= 0)
CONSTRAINT `ck_costos_estimados_3` CHECK (importe >= 0)
CONSTRAINT `ck_costo_intervalo` CHECK ((inferior IS NULL OR (inferior >= 0 AND inferior <= importe)) AND (superior IS NULL OR superior >= importe))
```

## auditoria

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `id` | `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT` | Identificador interno. |
| `organizacion_id` | `BIGINT UNSIGNED NOT NULL` | Ámbito del registro. |
| `usuario_id` | `BIGINT UNSIGNED NULL` | NULL para servicio. |
| `fecha_utc` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Instante del evento. |
| `accion` | `VARCHAR(100) NOT NULL` | Cambio, acceso sensible o transición. |
| `entidad` | `VARCHAR(80) NOT NULL` | Tipo del recurso. |
| `entidad_id` | `VARCHAR(80) NOT NULL` | Referencia auditada sin FK polimórfica. |
| `detalle_json` | `JSON NOT NULL` | Antes y después redactados sin credenciales. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (`id`)
KEY `ix_auditoria_1` (`organizacion_id`, `fecha_utc`)
CONSTRAINT `fk_auditoria_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
CONSTRAINT `fk_auditoria_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
```

## esquema_versiones

| Campo | Definición SQL | Descripción |
| --- | --- | --- |
| `version` | `VARCHAR(40) NOT NULL` | Sin comentario en el SQL. |
| `descripcion` | `VARCHAR(255) NOT NULL` | Sin comentario en el SQL. |
| `aplicada_en` | `DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)` | Sin comentario en el SQL. |

Claves y restricciones declaradas:

```sql
PRIMARY KEY (version)
```
