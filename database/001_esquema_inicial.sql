-- Sistema Hídrico Inteligente | Esquema base v1 | 19 septiembre 2026
-- DDL para MySQL 8.4. Importar en un esquema de desarrollo vacío.
-- Sin DROP, datos de ejemplo ni credenciales. No es una migración incremental.
-- Validaciones complementarias y evolución: database/README.md.
SET NAMES utf8mb4;
CREATE DATABASE sistema_hidrico CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sistema_hidrico;
SET time_zone = '+00:00';

-- Agrupa instalaciones y determina el ámbito de acceso.
CREATE TABLE `organizaciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `nombre` VARCHAR(160) NOT NULL COMMENT 'Nombre de la organización o grupo familiar.',
  `tipo` ENUM('hogar','empresa','institucion') NOT NULL COMMENT 'Tipo de titular.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Baja lógica.',
  `creado_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Alta en UTC.',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB;

-- Identidad de las personas que utilizan el sistema.
CREATE TABLE `usuarios` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `nombre` VARCHAR(160) NOT NULL COMMENT 'Nombre visible.',
  `email` VARCHAR(254) NOT NULL COMMENT 'Correo normalizado.',
  `password_hash` VARCHAR(255) NOT NULL COMMENT 'Hash Argon2id; nunca contraseña en texto.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Acceso habilitado.',
  `creado_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Alta UTC.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_usuarios_1` (`email`)
) ENGINE=InnoDB;

-- Catálogo de roles; permisos definidos en el backend.
CREATE TABLE `roles` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `codigo` VARCHAR(40) NOT NULL COMMENT 'administrador, operador, analista o lector.',
  `descripcion` VARCHAR(255) NOT NULL COMMENT 'Alcance funcional.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_roles_1` (`codigo`)
) ENGINE=InnoDB;

-- Relaciona usuarios con organizaciones y un rol por organización.
CREATE TABLE `membresias` (
  `usuario_id` BIGINT UNSIGNED NOT NULL COMMENT 'Persona autorizada.',
  `organizacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito de acceso.',
  `rol_id` BIGINT UNSIGNED NOT NULL COMMENT 'Rol asignado.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Membresía vigente.',
  PRIMARY KEY (`usuario_id`, `organizacion_id`),
  CONSTRAINT `fk_membresias_1` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_membresias_2` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_membresias_3` FOREIGN KEY (`rol_id`) REFERENCES `roles` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- Clasificación de las instalaciones para contextualizar el consumo.
CREATE TABLE `sectores` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `codigo` VARCHAR(40) NOT NULL COMMENT 'vivienda, hospital, lavadero, industria, etc.',
  `nombre` VARCHAR(100) NOT NULL COMMENT 'Nombre descriptivo.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_sectores_1` (`codigo`)
) ENGINE=InnoDB;

-- Una vivienda, sede o establecimiento operativo.
CREATE TABLE `instalaciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `organizacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Titular de la instalación.',
  `sector_id` BIGINT UNSIGNED NOT NULL COMMENT 'Sector de actividad.',
  `nombre` VARCHAR(160) NOT NULL COMMENT 'Nombre de sede o vivienda.',
  `zona_horaria` VARCHAR(64) NOT NULL DEFAULT 'America/Lima' COMMENT 'Calendario de agregación local.',
  `contexto_json` JSON NULL COMMENT 'Horarios, turnos y capacidad agregada; sin datos personales de pacientes.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Baja lógica.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_instalaciones_1` (`id`, `organizacion_id`),
  CONSTRAINT `fk_instalaciones_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_instalaciones_2` FOREIGN KEY (`sector_id`) REFERENCES `sectores` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- Describe geometría y capacidad de cada depósito.
CREATE TABLE `reservorios` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Instalación propietaria.',
  `nombre` VARCHAR(100) NOT NULL COMMENT 'Nombre del depósito.',
  `capacidad_l` DECIMAL(14,3) NOT NULL COMMENT 'Capacidad útil en litros.',
  `altura_util_cm` DECIMAL(10,3) NOT NULL COMMENT 'Altura calibrada.',
  `geometria_json` JSON NOT NULL COMMENT 'Curva nivel-volumen y versión de calibración.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Baja lógica.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reservorios_1` (`id`, `instalacion_id`),
  CONSTRAINT `fk_reservorios_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_reservorios_1` CHECK (capacidad_l > 0),
  CONSTRAINT `ck_reservorios_2` CHECK (altura_util_cm > 0)
) ENGINE=InnoDB;

-- Frontera física donde se mide agua sin duplicar volúmenes.
CREATE TABLE `puntos_medicion` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Instalación propietaria.',
  `reservorio_id` BIGINT UNSIGNED NULL COMMENT 'Depósito relacionado; NULL para acometida general.',
  `nombre` VARCHAR(120) NOT NULL COMMENT 'Ubicación del punto.',
  `funcion` ENUM('suministro','entrada_reservorio','salida_reservorio','consumo_directo','nivel') NOT NULL COMMENT 'Papel hidráulico.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Punto vigente.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_puntos_medicion_1` (`id`, `instalacion_id`),
  CONSTRAINT `fk_puntos_medicion_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_puntos_medicion_2` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_punto_reservorio` CHECK (funcion NOT IN ('entrada_reservorio','salida_reservorio','nivel') OR reservorio_id IS NOT NULL)
) ENGINE=InnoDB;

-- Inventario de ESP32 e identidad de comunicación.
CREATE TABLE `dispositivos_iot` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Instalación propietaria.',
  `uid` VARCHAR(80) NOT NULL COMMENT 'Identificador público inmutable.',
  `credencial_ref` VARCHAR(255) NOT NULL COMMENT 'Referencia al certificado o secreto protegido.',
  `firmware` VARCHAR(40) NOT NULL COMMENT 'Versión instalada.',
  `ultima_comunicacion` DATETIME(3) NULL COMMENT 'Último mensaje aceptado.',
  `estado` ENUM('alta','activo','sin_conexion','revocado') NOT NULL DEFAULT 'alta' COMMENT 'Estado operativo.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia inmutable; usar dispositivos separados para simulación.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_dispositivos_iot_1` (`uid`),
  UNIQUE KEY `uq_dispositivos_iot_2` (`id`, `instalacion_id`),
  CONSTRAINT `fk_dispositivos_iot_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  UNIQUE KEY `uq_dispositivo_origen` (`id`, `origen`)
) ENGINE=InnoDB;

-- Sensor físico asignado a un punto y a un dispositivo.
CREATE TABLE `sensores` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Campo de integridad del ámbito.',
  `dispositivo_id` BIGINT UNSIGNED NOT NULL COMMENT 'ESP32 responsable.',
  `punto_id` BIGINT UNSIGNED NOT NULL COMMENT 'Punto observado.',
  `canal` VARCHAR(40) NOT NULL COMMENT 'Canal lógico del dispositivo.',
  `tipo` ENUM('caudal','nivel','presion','ph','turbidez') NOT NULL COMMENT 'Magnitudes permitidas según tipo.',
  `modelo` VARCHAR(100) NULL COMMENT 'Modelo del fabricante.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Vigencia del sensor.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_sensores_1` (`dispositivo_id`, `canal`),
  UNIQUE KEY `uq_sensores_2` (`id`, `dispositivo_id`),
  CONSTRAINT `fk_sensores_1` FOREIGN KEY (`dispositivo_id`, `instalacion_id`) REFERENCES `dispositivos_iot` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sensores_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- Conserva parámetros que convierten señal a unidad física.
CREATE TABLE `calibraciones_sensor` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador de versión.',
  `sensor_id` BIGINT UNSIGNED NOT NULL COMMENT 'Sensor calibrado.',
  `version` INT UNSIGNED NOT NULL COMMENT 'Versión ascendente.',
  `vigente_desde` DATETIME(3) NOT NULL COMMENT 'Inicio UTC.',
  `vigente_hasta` DATETIME(3) NULL COMMENT 'Fin exclusivo, si corresponde.',
  `parametros_json` JSON NOT NULL COMMENT 'Factor pulsos por litro, offsets, rango válido e incertidumbre.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_calibraciones_sensor_1` (`sensor_id`, `version`),
  UNIQUE KEY `uq_calibraciones_sensor_2` (`id`, `sensor_id`),
  CONSTRAINT `fk_calibraciones_sensor_1` FOREIGN KEY (`sensor_id`) REFERENCES `sensores` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_calibraciones_sensor_1` CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde),
  CONSTRAINT `ck_calibracion_version` CHECK (version > 0)
) ENGINE=InnoDB;

-- Inventario de bombas y válvulas controlables.
CREATE TABLE `actuadores` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito físico.',
  `dispositivo_id` BIGINT UNSIGNED NOT NULL COMMENT 'Controlador local.',
  `reservorio_id` BIGINT UNSIGNED NULL COMMENT 'Depósito asociado.',
  `canal` VARCHAR(40) NOT NULL COMMENT 'Canal lógico.',
  `tipo` ENUM('bomba','valvula') NOT NULL COMMENT 'Tipo de actuador.',
  `estado_seguro` ENUM('apagado','abierto','cerrado') NOT NULL COMMENT 'Definido por evaluación del proceso.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Control habilitable.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_actuadores_1` (`dispositivo_id`, `canal`),
  UNIQUE KEY `uq_actuadores_2` (`id`, `dispositivo_id`),
  UNIQUE KEY `uq_actuadores_3` (`id`, `instalacion_id`),
  CONSTRAINT `fk_actuadores_1` FOREIGN KEY (`dispositivo_id`, `instalacion_id`) REFERENCES `dispositivos_iot` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_actuadores_2` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_actuador_seguro` CHECK ((tipo = 'bomba' AND estado_seguro = 'apagado') OR (tipo = 'valvula' AND estado_seguro IN ('abierto','cerrado')))
) ENGINE=InnoDB;

-- Sobre original para deduplicar, auditar y reprocesar telemetría.
CREATE TABLE `mensajes_iot` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `dispositivo_id` BIGINT UNSIGNED NOT NULL COMMENT 'Identidad autenticada.',
  `boot_id` CHAR(36) NOT NULL COMMENT 'UUID de arranque.',
  `secuencia` BIGINT UNSIGNED NOT NULL COMMENT 'Secuencia creciente por arranque.',
  `capturado_en` DATETIME(3) NOT NULL COMMENT 'Tiempo del ESP32.',
  `recibido_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Tiempo del servidor.',
  `schema_version` SMALLINT UNSIGNED NOT NULL COMMENT 'Versión del contrato JSON.',
  `tipo` ENUM('telemetria','estado','evento','ack') NOT NULL COMMENT 'Tipo del sobre.',
  `reloj_valido` BOOLEAN NOT NULL COMMENT 'Sincronización verificada.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia explícita.',
  `cuerpo_json` JSON NOT NULL COMMENT 'Mensaje original sin secretos.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_mensajes_iot_1` (`dispositivo_id`, `boot_id`, `secuencia`),
  UNIQUE KEY `uq_mensajes_iot_2` (`id`, `dispositivo_id`),
  KEY `ix_mensajes_iot_1` (`recibido_en`),
  CONSTRAINT `fk_mensajes_iot_1` FOREIGN KEY (`dispositivo_id`) REFERENCES `dispositivos_iot` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_mensaje_origen` FOREIGN KEY (`dispositivo_id`, `origen`) REFERENCES `dispositivos_iot` (`id`, `origen`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  KEY `ix_mensajes_dispositivo_fecha` (`dispositivo_id`, `capturado_en`)
) ENGINE=InnoDB;

-- Una magnitud escalar de un sensor por mensaje.
CREATE TABLE `mediciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `mensaje_id` BIGINT UNSIGNED NOT NULL COMMENT 'Sobre original.',
  `dispositivo_id` BIGINT UNSIGNED NOT NULL COMMENT 'Refuerzo de integridad del origen.',
  `sensor_id` BIGINT UNSIGNED NOT NULL COMMENT 'Sensor físico.',
  `calibracion_id` BIGINT UNSIGNED NULL COMMENT 'Versión aplicada.',
  `capturado_en` DATETIME(3) NOT NULL COMMENT 'Instante de la lectura.',
  `magnitud` ENUM('caudal_lmin','contador_l','nivel_cm','presion_kpa','ph','turbidez_ntu') NOT NULL COMMENT 'Nombre que fija la unidad canónica.',
  `valor` DOUBLE NULL COMMENT 'NULL cuando no existe lectura utilizable.',
  `calidad` ENUM('valida','sospechosa','invalida','sin_dato') NOT NULL COMMENT 'Calidad preservada.',
  `error_codigo` VARCHAR(50) NULL COMMENT 'Motivo del fallo.',
  `contador_epoch` INT UNSIGNED NULL COMMENT 'Época independiente ante reinicio del totalizador.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_mediciones_1` (`mensaje_id`, `sensor_id`, `magnitud`),
  KEY `ix_mediciones_1` (`sensor_id`, `magnitud`, `capturado_en`),
  CONSTRAINT `fk_mediciones_1` FOREIGN KEY (`mensaje_id`, `dispositivo_id`) REFERENCES `mensajes_iot` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_mediciones_2` FOREIGN KEY (`sensor_id`, `dispositivo_id`) REFERENCES `sensores` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_mediciones_3` FOREIGN KEY (`calibracion_id`, `sensor_id`) REFERENCES `calibraciones_sensor` (`id`, `sensor_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_mediciones_1` CHECK (calidad NOT IN ('valida','sospechosa') OR valor IS NOT NULL),
  CONSTRAINT `ck_medicion_sin_dato` CHECK (calidad <> 'sin_dato' OR valor IS NULL),
  CONSTRAINT `ck_medicion_error` CHECK (calidad NOT IN ('invalida','sin_dato') OR error_codigo IS NOT NULL),
  CONSTRAINT `ck_medicion_contador` CHECK ((magnitud = 'contador_l' AND contador_epoch IS NOT NULL) OR (magnitud <> 'contador_l' AND contador_epoch IS NULL)),
  CONSTRAINT `ck_medicion_rango` CHECK (calidad NOT IN ('valida','sospechosa') OR valor >= 0)
) ENGINE=InnoDB;

-- Estado observado o estimado de bomba o válvula.
CREATE TABLE `estados_actuador` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `mensaje_id` BIGINT UNSIGNED NOT NULL COMMENT 'Sobre original.',
  `dispositivo_id` BIGINT UNSIGNED NOT NULL COMMENT 'Controlador.',
  `actuador_id` BIGINT UNSIGNED NOT NULL COMMENT 'Actuador reportado.',
  `capturado_en` DATETIME(3) NOT NULL COMMENT 'Instante observado.',
  `estado` ENUM('encendido','apagado','abierto','cerrado','desconocido') NOT NULL COMMENT 'Estado real si hay retroalimentación.',
  `fuente` ENUM('retroalimentacion','salida_logica') NOT NULL COMMENT 'Distingue confirmación física de señal de mando.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_estados_actuador_1` (`mensaje_id`, `actuador_id`),
  KEY `ix_estados_actuador_1` (`actuador_id`, `capturado_en`),
  CONSTRAINT `fk_estados_actuador_1` FOREIGN KEY (`mensaje_id`, `dispositivo_id`) REFERENCES `mensajes_iot` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_estados_actuador_2` FOREIGN KEY (`actuador_id`, `dispositivo_id`) REFERENCES `actuadores` (`id`, `dispositivo_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- Volúmenes agregados por punto e intervalo no solapado.
CREATE TABLE `consumo_historico` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `punto_id` BIGINT UNSIGNED NOT NULL COMMENT 'Frontera de medición.',
  `inicio_utc` DATETIME(3) NOT NULL COMMENT 'Inicio inclusivo.',
  `fin_utc` DATETIME(3) NOT NULL COMMENT 'Fin exclusivo.',
  `granularidad` ENUM('minuto','hora','dia') NOT NULL COMMENT 'Nivel de agregación.',
  `volumen_l` DECIMAL(16,3) NULL COMMENT 'Volumen medido o reconstruido; NULL si no calculable.',
  `cobertura` DECIMAL(5,4) NOT NULL COMMENT 'Fracción temporal válida de 0 a 1.',
  `calidad` ENUM('completo','parcial','estimado','invalido') NOT NULL COMMENT 'Fiabilidad del agregado.',
  `metodo` ENUM('totalizador','integracion','agregacion','estimacion') NOT NULL COMMENT 'Procedimiento de cálculo.',
  `version_calculo` VARCHAR(40) NOT NULL COMMENT 'Versión de transformación.',
  `actualizado_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT 'Último recálculo.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia de los datos utilizados; no mezclar orígenes.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_consumo_historico_1` (`punto_id`, `origen`, `granularidad`, `inicio_utc`),
  CONSTRAINT `fk_consumo_historico_1` FOREIGN KEY (`punto_id`) REFERENCES `puntos_medicion` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_consumo_historico_1` CHECK (fin_utc > inicio_utc),
  CONSTRAINT `ck_consumo_historico_2` CHECK (cobertura BETWEEN 0 AND 1),
  CONSTRAINT `ck_consumo_historico_3` CHECK (volumen_l IS NULL OR volumen_l >= 0),
  CONSTRAINT `ck_consumo_utilizable` CHECK (calidad = 'invalido' OR volumen_l IS NOT NULL)
) ENGINE=InnoDB;

-- Versiones de frecuencia, alertas y políticas locales.
CREATE TABLE `configuraciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito de la configuración.',
  `version` INT UNSIGNED NOT NULL COMMENT 'Versión ascendente.',
  `vigente_desde` DATETIME(3) NOT NULL COMMENT 'Inicio de vigencia.',
  `parametros_json` JSON NOT NULL COMMENT 'Cadencias, límites por reservorio y actuador, horarios y umbrales.',
  `creado_por` BIGINT UNSIGNED NOT NULL COMMENT 'Usuario responsable.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_configuraciones_1` (`instalacion_id`, `version`),
  UNIQUE KEY `uq_configuraciones_2` (`id`, `instalacion_id`),
  CONSTRAINT `fk_configuraciones_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_configuraciones_2` FOREIGN KEY (`creado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_configuracion_version` CHECK (version > 0)
) ENGINE=InnoDB;

-- Una fila por artefacto entrenado y versionado.
CREATE TABLE `modelos_ml` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador de versión.',
  `organizacion_id` BIGINT UNSIGNED NULL COMMENT 'NULL en modelo global autorizado.',
  `instalacion_id` BIGINT UNSIGNED NULL COMMENT 'NULL si se comparte en su ámbito.',
  `nombre` VARCHAR(100) NOT NULL COMMENT 'Nombre lógico.',
  `version` VARCHAR(60) NOT NULL COMMENT 'Versión globalmente única para el nombre.',
  `objetivo` ENUM('consumo','anomalias') NOT NULL COMMENT 'Tarea de aprendizaje.',
  `algoritmo` VARCHAR(80) NOT NULL COMMENT 'Familia y configuración.',
  `entrenado_hasta` DATETIME(3) NOT NULL COMMENT 'Último dato elegible.',
  `artefacto_uri` VARCHAR(500) NOT NULL COMMENT 'Ruta protegida del modelo.',
  `manifest_json` JSON NOT NULL COMMENT 'Hash de dataset, variables, dependencias y particiones.',
  `metricas_json` JSON NULL COMMENT 'Métricas por horizonte, sector y partición.',
  `estado` ENUM('candidato','activo','retirado') NOT NULL COMMENT 'Ciclo de despliegue.',
  `origen_entrenamiento` ENUM('real','simulado','mixto') NOT NULL COMMENT 'Procedencia del dataset de entrenamiento.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_modelos_ml_1` (`nombre`, `version`),
  CONSTRAINT `fk_modelos_ml_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_modelos_ml_2` FOREIGN KEY (`instalacion_id`, `organizacion_id`) REFERENCES `instalaciones` (`id`, `organizacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_modelos_ml_1` CHECK (instalacion_id IS NULL OR organizacion_id IS NOT NULL)
) ENGINE=InnoDB;

-- Perfil aprendido por punto, hora y día de semana.
CREATE TABLE `patrones_consumo` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `punto_id` BIGINT UNSIGNED NOT NULL COMMENT 'Punto perfilado.',
  `version` INT UNSIGNED NOT NULL COMMENT 'Versión del perfil.',
  `dia_semana` TINYINT UNSIGNED NOT NULL COMMENT '0 lunes a 6 domingo, hora local.',
  `hora` TINYINT UNSIGNED NOT NULL COMMENT '0 a 23.',
  `p10_l` DOUBLE NOT NULL COMMENT 'Percentil 10 horario.',
  `mediana_l` DOUBLE NOT NULL COMMENT 'Mediana de referencia.',
  `p90_l` DOUBLE NOT NULL COMMENT 'Percentil 90 horario.',
  `n_observaciones` INT UNSIGNED NOT NULL COMMENT 'Soporte del perfil.',
  `aprendido_hasta` DATETIME(3) NOT NULL COMMENT 'Fin de los datos utilizados.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia de los datos utilizados; no mezclar orígenes.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_patrones_consumo_1` (`punto_id`, `origen`, `version`, `dia_semana`, `hora`),
  CONSTRAINT `fk_patrones_consumo_1` FOREIGN KEY (`punto_id`) REFERENCES `puntos_medicion` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_patrones_consumo_1` CHECK (dia_semana <= 6),
  CONSTRAINT `ck_patrones_consumo_2` CHECK (hora <= 23),
  CONSTRAINT `ck_patrones_consumo_3` CHECK (p10_l <= mediana_l AND mediana_l <= p90_l),
  CONSTRAINT `ck_patrones_soporte` CHECK (p10_l >= 0 AND n_observaciones > 0)
) ENGINE=InnoDB;

-- Pronósticos de consumo o nivel con origen y horizonte explícitos.
CREATE TABLE `predicciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Instalación objetivo.',
  `punto_id` BIGINT UNSIGNED NULL COMMENT 'Obligatorio en consumo.',
  `reservorio_id` BIGINT UNSIGNED NULL COMMENT 'Obligatorio en volumen disponible.',
  `modelo_id` BIGINT UNSIGNED NULL COMMENT 'NULL para baseline o balance físico sin ML.',
  `variable` ENUM('consumo_l','volumen_reservorio_l') NOT NULL COMMENT 'Unidad y objetivo.',
  `emitida_en` DATETIME(3) NOT NULL COMMENT 'Instante real de inferencia.',
  `datos_hasta` DATETIME(3) NOT NULL COMMENT 'Último dato disponible.',
  `objetivo_inicio` DATETIME(3) NOT NULL COMMENT 'Inicio del intervalo o instante de nivel.',
  `objetivo_fin` DATETIME(3) NOT NULL COMMENT 'Fin exclusivo; igual a inicio para nivel puntual.',
  `estimado` DOUBLE NOT NULL COMMENT 'Valor central.',
  `inferior` DOUBLE NULL COMMENT 'Extremo inferior predictivo.',
  `superior` DOUBLE NULL COMMENT 'Extremo superior predictivo.',
  `cobertura_nominal` DECIMAL(5,4) NULL COMMENT 'Nivel del intervalo si está calibrado.',
  `escenario_json` JSON NOT NULL COMMENT 'Plan de llenado, versión de features y supuestos.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia de los datos utilizados; no mezclar orígenes.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_predicciones_1` (`id`, `instalacion_id`),
  KEY `ix_predicciones_1` (`instalacion_id`, `variable`, `emitida_en`),
  CONSTRAINT `fk_predicciones_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_predicciones_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_predicciones_3` FOREIGN KEY (`reservorio_id`, `instalacion_id`) REFERENCES `reservorios` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_predicciones_4` FOREIGN KEY (`modelo_id`) REFERENCES `modelos_ml` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_predicciones_1` CHECK ((variable = 'consumo_l' AND punto_id IS NOT NULL AND reservorio_id IS NULL AND objetivo_fin > objetivo_inicio) OR (variable = 'volumen_reservorio_l' AND reservorio_id IS NOT NULL AND punto_id IS NULL AND objetivo_fin = objetivo_inicio)),
  CONSTRAINT `ck_predicciones_2` CHECK (estimado >= 0),
  CONSTRAINT `ck_predicciones_3` CHECK (datos_hasta <= emitida_en),
  CONSTRAINT `ck_predicciones_4` CHECK (inferior IS NULL OR inferior <= estimado),
  CONSTRAINT `ck_predicciones_5` CHECK (superior IS NULL OR superior >= estimado),
  CONSTRAINT `ck_predicciones_6` CHECK (cobertura_nominal IS NULL OR cobertura_nominal BETWEEN 0 AND 1)
) ENGINE=InnoDB;

-- Eventos inusuales y confirmación humana de su causa.
CREATE TABLE `anomalias` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito del evento.',
  `punto_id` BIGINT UNSIGNED NULL COMMENT 'Punto involucrado.',
  `modelo_id` BIGINT UNSIGNED NULL COMMENT 'Versión del detector, si aplica.',
  `inicio_utc` DATETIME(3) NOT NULL COMMENT 'Inicio del evento.',
  `fin_utc` DATETIME(3) NULL COMMENT 'Fin; NULL si continúa.',
  `tipo` ENUM('consumo','posible_fuga','sensor','nivel') NOT NULL COMMENT 'Clasificación inicial.',
  `score_raw` DOUBLE NULL COMMENT 'Salida original del detector.',
  `riesgo` DECIMAL(5,2) NULL COMMENT 'Índice 0 a 100, no probabilidad.',
  `evidencia_json` JSON NOT NULL COMMENT 'Reglas, duración, residuos, calidad y versión del índice.',
  `etiqueta` ENUM('pendiente','normal','fuga_confirmada','otro_evento','fallo_sensor') NOT NULL DEFAULT 'pendiente' COMMENT 'Verdad de referencia tras revisión.',
  `revisado_por` BIGINT UNSIGNED NULL COMMENT 'Responsable de etiqueta.',
  `revisado_en` DATETIME(3) NULL COMMENT 'Fecha de etiquetado.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia de los datos utilizados; no mezclar orígenes.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_anomalias_1` (`id`, `instalacion_id`),
  KEY `ix_anomalias_1` (`instalacion_id`, `inicio_utc`),
  CONSTRAINT `fk_anomalias_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_anomalias_2` FOREIGN KEY (`punto_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_anomalias_3` FOREIGN KEY (`modelo_id`) REFERENCES `modelos_ml` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_anomalias_4` FOREIGN KEY (`revisado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_anomalias_1` CHECK (riesgo IS NULL OR riesgo BETWEEN 0 AND 100),
  CONSTRAINT `ck_anomalias_2` CHECK (fin_utc IS NULL OR fin_utc > inicio_utc),
  CONSTRAINT `ck_anomalia_revision` CHECK ((etiqueta = 'pendiente' AND revisado_por IS NULL AND revisado_en IS NULL) OR (etiqueta <> 'pendiente' AND revisado_por IS NOT NULL AND revisado_en IS NOT NULL))
) ENGINE=InnoDB;

-- Aviso operativo con ciclo de atención y deduplicación.
CREATE TABLE `alertas` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito autorizado.',
  `anomalia_id` BIGINT UNSIGNED NULL COMMENT 'Evento relacionado.',
  `prediccion_id` BIGINT UNSIGNED NULL COMMENT 'Pronóstico relacionado.',
  `nivel` ENUM('informativa','preventiva','critica') NOT NULL COMMENT 'Prioridad operativa.',
  `mensaje` VARCHAR(1000) NOT NULL COMMENT 'Texto con evidencia e incertidumbre.',
  `estado` ENUM('abierta','reconocida','resuelta','descartada') NOT NULL DEFAULT 'abierta' COMMENT 'Estado de atención.',
  `dedup_key` VARCHAR(191) NOT NULL COMMENT 'Clave estable por episodio.',
  `creada_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Fecha UTC.',
  `cerrada_en` DATETIME(3) NULL COMMENT 'Cierre del episodio.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_alertas_1` (`instalacion_id`, `dedup_key`),
  KEY `ix_alertas_1` (`instalacion_id`, `estado`, `creada_en`),
  CONSTRAINT `fk_alertas_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_alertas_2` FOREIGN KEY (`anomalia_id`, `instalacion_id`) REFERENCES `anomalias` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_alertas_3` FOREIGN KEY (`prediccion_id`, `instalacion_id`) REFERENCES `predicciones` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_alerta_cierre` CHECK ((estado IN ('abierta','reconocida') AND cerrada_en IS NULL) OR (estado IN ('resuelta','descartada') AND cerrada_en IS NOT NULL AND cerrada_en >= creada_en))
) ENGINE=InnoDB;

-- Entrega de una alerta a un usuario por un canal.
CREATE TABLE `notificaciones` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `alerta_id` BIGINT UNSIGNED NOT NULL COMMENT 'Alerta fuente.',
  `usuario_id` BIGINT UNSIGNED NOT NULL COMMENT 'Destinatario autorizado al enviar.',
  `canal` ENUM('web','movil','email','telegram','whatsapp') NOT NULL COMMENT 'Web y móvil; otros canales futuros.',
  `estado` ENUM('pendiente','enviada','fallida') NOT NULL DEFAULT 'pendiente' COMMENT 'Estado de entrega.',
  `intentos` SMALLINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'Reintentos realizados.',
  `enviada_en` DATETIME(3) NULL COMMENT 'Entrega al canal.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_notificaciones_1` (`alerta_id`, `usuario_id`, `canal`),
  CONSTRAINT `fk_notificaciones_1` FOREIGN KEY (`alerta_id`) REFERENCES `alertas` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_notificaciones_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  KEY `ix_notificacion_usuario_estado` (`usuario_id`, `estado`, `id`)
) ENGINE=InnoDB;

-- Orden persistida antes de publicar y resultado de ejecución.
CREATE TABLE `acciones_control` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito del control.',
  `actuador_id` BIGINT UNSIGNED NOT NULL COMMENT 'Actuador destino.',
  `configuracion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Política aplicada.',
  `solicitado_por` BIGINT UNSIGNED NULL COMMENT 'NULL para motor automático.',
  `command_id` CHAR(36) NOT NULL COMMENT 'UUID para idempotencia.',
  `modo` ENUM('manual','automatico') NOT NULL COMMENT 'Origen funcional.',
  `accion` ENUM('encender','apagar','abrir','cerrar') NOT NULL COMMENT 'Acción solicitada.',
  `creada_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Instante de solicitud.',
  `expira_en` DATETIME(3) NOT NULL COMMENT 'Caducidad de la orden.',
  `estado` ENUM('pendiente','publicada','aceptada','ejecutada','rechazada','expirada','desconocida') NOT NULL DEFAULT 'pendiente' COMMENT 'Ciclo completo; desconocida si falta confirmación.',
  `evidencia_json` JSON NOT NULL COMMENT 'Permisos, reglas, predicciones y resultado de interbloqueos.',
  `confirmada_en` DATETIME(3) NULL COMMENT 'Confirmación del controlador.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_acciones_control_1` (`command_id`),
  KEY `ix_acciones_control_1` (`estado`, `creada_en`),
  CONSTRAINT `fk_acciones_control_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_acciones_control_2` FOREIGN KEY (`actuador_id`, `instalacion_id`) REFERENCES `actuadores` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_acciones_control_3` FOREIGN KEY (`configuracion_id`, `instalacion_id`) REFERENCES `configuraciones` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_acciones_control_4` FOREIGN KEY (`solicitado_por`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_acciones_control_1` CHECK (expira_en > creada_en),
  CONSTRAINT `ck_control_manual` CHECK (modo <> 'manual' OR solicitado_por IS NOT NULL),
  KEY `ix_control_instalacion_fecha` (`instalacion_id`, `creada_en`)
) ENGINE=InnoDB;

-- Proveedor de agua y fuente verificable de tarifas.
CREATE TABLE `empresas_agua` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `nombre` VARCHAR(160) NOT NULL COMMENT 'Empresa prestadora.',
  `fuente_url` VARCHAR(500) NULL COMMENT 'Página oficial de consulta.',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB;

-- Versión tarifaria por proveedor y categoría.
CREATE TABLE `tarifas` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador de versión.',
  `empresa_id` BIGINT UNSIGNED NOT NULL COMMENT 'Prestador.',
  `categoria` VARCHAR(80) NOT NULL COMMENT 'Categoría facturable.',
  `vigente_desde` DATE NOT NULL COMMENT 'Inicio inclusivo.',
  `vigente_hasta` DATE NULL COMMENT 'Fin exclusivo.',
  `moneda` CHAR(3) NOT NULL DEFAULT 'PEN' COMMENT 'Código monetario.',
  `cargo_fijo` DECIMAL(12,4) NOT NULL COMMENT 'Cargo fijo por ciclo.',
  `reglas_json` JSON NOT NULL COMMENT 'Impuestos, saneamiento, mínimos, prorrateo y redondeo aplicables.',
  `fuente_url` VARCHAR(500) NOT NULL COMMENT 'Documento tarifario; ejemplo ficticio identificado.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_tarifas_1` (`empresa_id`, `categoria`, `vigente_desde`),
  CONSTRAINT `fk_tarifas_1` FOREIGN KEY (`empresa_id`) REFERENCES `empresas_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_tarifas_1` CHECK (cargo_fijo >= 0),
  CONSTRAINT `ck_tarifas_2` CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde)
) ENGINE=InnoDB;

-- Bloques marginales del consumo facturable.
CREATE TABLE `tarifa_tramos` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `tarifa_id` BIGINT UNSIGNED NOT NULL COMMENT 'Versión tarifaria.',
  `desde_m3` DECIMAL(14,4) NOT NULL COMMENT 'Límite inferior del tramo.',
  `hasta_m3` DECIMAL(14,4) NULL COMMENT 'Límite superior; NULL sin límite.',
  `precio_m3` DECIMAL(12,6) NOT NULL COMMENT 'Precio marginal por m³.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_tarifa_tramos_1` (`tarifa_id`, `desde_m3`),
  CONSTRAINT `fk_tarifa_tramos_1` FOREIGN KEY (`tarifa_id`) REFERENCES `tarifas` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_tarifa_tramos_1` CHECK (desde_m3 >= 0),
  CONSTRAINT `ck_tarifa_tramos_2` CHECK (hasta_m3 IS NULL OR hasta_m3 > desde_m3),
  CONSTRAINT `ck_tarifa_tramos_3` CHECK (precio_m3 >= 0)
) ENGINE=InnoDB;

-- Suministro facturable y relación con el medidor de acometida.
CREATE TABLE `contratos_agua` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `instalacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Instalación contratante.',
  `empresa_id` BIGINT UNSIGNED NOT NULL COMMENT 'Proveedor del suministro.',
  `punto_facturable_id` BIGINT UNSIGNED NOT NULL COMMENT 'Punto con función suministro.',
  `codigo_suministro` VARCHAR(100) NOT NULL COMMENT 'Código de contrato; acceso restringido.',
  `categoria` VARCHAR(80) NOT NULL COMMENT 'Categoría del cliente.',
  `inicio_ciclo` DATE NOT NULL COMMENT 'Inicio del ciclo vigente.',
  `fin_ciclo` DATE NOT NULL COMMENT 'Fin exclusivo del ciclo vigente.',
  `activo` BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Vigencia del contrato.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_contratos_agua_1` (`empresa_id`, `codigo_suministro`),
  CONSTRAINT `fk_contratos_agua_1` FOREIGN KEY (`instalacion_id`) REFERENCES `instalaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_contratos_agua_2` FOREIGN KEY (`empresa_id`) REFERENCES `empresas_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_contratos_agua_3` FOREIGN KEY (`punto_facturable_id`, `instalacion_id`) REFERENCES `puntos_medicion` (`id`, `instalacion_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_contratos_agua_1` CHECK (fin_ciclo > inicio_ciclo)
) ENGINE=InnoDB;

-- Historial auditable del consumo y recibo proyectados.
CREATE TABLE `costos_estimados` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `contrato_id` BIGINT UNSIGNED NOT NULL COMMENT 'Suministro proyectado.',
  `calculado_en` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Momento del cálculo.',
  `inicio_ciclo` DATE NOT NULL COMMENT 'Ciclo preservado históricamente.',
  `fin_ciclo` DATE NOT NULL COMMENT 'Fin exclusivo.',
  `volumen_m3` DECIMAL(16,4) NOT NULL COMMENT 'Medido a la fecha más pronóstico restante.',
  `importe` DECIMAL(14,2) NOT NULL COMMENT 'Estimación monetaria.',
  `inferior` DECIMAL(14,2) NULL COMMENT 'Extremo monetario inferior.',
  `superior` DECIMAL(14,2) NULL COMMENT 'Extremo monetario superior.',
  `detalle_json` JSON NOT NULL COMMENT 'IDs de tarifas y predicciones, desglose, moneda, supuestos y calidad.',
  `origen` ENUM('real','simulado') NOT NULL COMMENT 'Procedencia de los datos utilizados; no mezclar orígenes.',
  PRIMARY KEY (`id`),
  KEY `ix_costos_estimados_1` (`contrato_id`, `calculado_en`),
  CONSTRAINT `fk_costos_estimados_1` FOREIGN KEY (`contrato_id`) REFERENCES `contratos_agua` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_costos_estimados_1` CHECK (fin_ciclo > inicio_ciclo),
  CONSTRAINT `ck_costos_estimados_2` CHECK (volumen_m3 >= 0),
  CONSTRAINT `ck_costos_estimados_3` CHECK (importe >= 0),
  CONSTRAINT `ck_costo_intervalo` CHECK ((inferior IS NULL OR (inferior >= 0 AND inferior <= importe)) AND (superior IS NULL OR superior >= importe))
) ENGINE=InnoDB;

-- Acciones sensibles de personas y servicios.
CREATE TABLE `auditoria` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Identificador interno.',
  `organizacion_id` BIGINT UNSIGNED NOT NULL COMMENT 'Ámbito del registro.',
  `usuario_id` BIGINT UNSIGNED NULL COMMENT 'NULL para servicio.',
  `fecha_utc` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT 'Instante del evento.',
  `accion` VARCHAR(100) NOT NULL COMMENT 'Cambio, acceso sensible o transición.',
  `entidad` VARCHAR(80) NOT NULL COMMENT 'Tipo del recurso.',
  `entidad_id` VARCHAR(80) NOT NULL COMMENT 'Referencia auditada sin FK polimórfica.',
  `detalle_json` JSON NOT NULL COMMENT 'Antes y después redactados sin credenciales.',
  PRIMARY KEY (`id`),
  KEY `ix_auditoria_1` (`organizacion_id`, `fecha_utc`),
  CONSTRAINT `fk_auditoria_1` FOREIGN KEY (`organizacion_id`) REFERENCES `organizaciones` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_auditoria_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- Catálogos iniciales: no contienen usuarios, credenciales ni telemetría ficticia.
INSERT INTO roles (codigo, descripcion) VALUES
('administrador', 'Gestiona miembros y recursos de su organización.'),
('operador', 'Supervisa la operación; control sujeto a permisos e interbloqueos.'),
('analista', 'Consulta datos, modelos y reportes autorizados.'),
('lector', 'Consulta indicadores y alertas autorizados.');

INSERT INTO sectores (codigo, nombre) VALUES
('vivienda', 'Vivienda'), ('edificio', 'Edificio'),
('empresa', 'Empresa'), ('industria', 'Industria'),
('hospital', 'Hospital'), ('hotel', 'Hotel'),
('colegio', 'Colegio'), ('universidad', 'Universidad'),
('restaurante', 'Restaurante'), ('lavadero', 'Lavadero'),
('otro', 'Otra instalación');

-- Registrar una versión únicamente después de ejecutar todos sus cambios.
CREATE TABLE esquema_versiones (
  version VARCHAR(40) NOT NULL,
  descripcion VARCHAR(255) NOT NULL,
  aplicada_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (version)
) ENGINE=InnoDB;

INSERT INTO esquema_versiones (version, descripcion)
VALUES ('001', 'Base inicial: multiusuario, web y móvil, telemetría y módulos futuros.');
