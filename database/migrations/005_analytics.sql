-- Requiere 004. Respaldar y detener escritores. DDL MySQL no es transaccional.
-- Ante fallo parcial: inspeccionar tablas y restaurar respaldo; no reintentar a ciegas.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_005()
BEGIN
  DECLARE tomado INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    IF tomado = 1 THEN DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones')); END IF;
    RESIGNAL;
  END;
  SELECT GET_LOCK(CONCAT(DATABASE(), ':migraciones'), 0) INTO tomado;
  IF COALESCE(tomado,0) <> 1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Otra migracion esta activa'; END IF;
  IF (SELECT MAX(version) FROM esquema_versiones) <> '004' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Se requiere version 004';
  END IF;
  CREATE TABLE analytics_ejecuciones (
    id CHAR(64) PRIMARY KEY,
    instalacion_id BIGINT UNSIGNED NOT NULL,
    origen ENUM('real','simulado') NOT NULL,
    desde DATETIME(3) NOT NULL,
    hasta DATETIME(3) NOT NULL,
    modelo VARCHAR(80) NOT NULL,
    dataset_hash CHAR(64) NOT NULL,
    resultado_json JSON NOT NULL COMMENT 'Patrones, features, predicciones, métricas y umbrales versionados',
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    UNIQUE KEY uq_analytics_scope (id,instalacion_id,origen),
    KEY ix_analytics_intervalo (instalacion_id,origen,hasta),
    FOREIGN KEY (instalacion_id) REFERENCES instalaciones(id),
    CHECK (hasta>desde)
  ) ENGINE=InnoDB;
  CREATE TABLE alertas_predictivas (
    id CHAR(64) PRIMARY KEY,
    ejecucion_id CHAR(64) NOT NULL,
    instalacion_id BIGINT UNSIGNED NOT NULL,
    origen ENUM('real','simulado') NOT NULL,
    tipo_alerta ENUM('nivel_bajo','consumo_alto','presion_baja','fuga_posible','calidad_agua','sensor_anomalo') NOT NULL,
    severidad ENUM('low','medium','high','critical') NOT NULL,
    probabilidad DOUBLE NOT NULL,
    fecha_estimada DATETIME(3) NOT NULL,
    estado ENUM('activa','resuelta','ignorada') NOT NULL DEFAULT 'activa',
    detalle_json JSON NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    actualizado_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    KEY ix_predictivas_filtros (instalacion_id,origen,fecha_estimada,estado),
    FOREIGN KEY (ejecucion_id,instalacion_id,origen) REFERENCES analytics_ejecuciones(id,instalacion_id,origen),
    CHECK (probabilidad BETWEEN 0 AND 1)
  ) ENGINE=InnoDB;
  IF (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()
      AND table_name IN ('analytics_ejecuciones','alertas_predictivas')) <> 2 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Verificacion de tablas fallida';
  END IF;
  INSERT INTO esquema_versiones(version,descripcion) VALUES ('005','Analitica baseline y alertas predictivas');
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_005();
DROP PROCEDURE migrar_005;
