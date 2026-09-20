-- Migración 003; requiere 002. Detener aplicaciones/escritores y respaldar antes.
-- No reejecutar tras fallo parcial: ver database/README.md. No contiene DROP TABLE.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_003()
BEGIN
  DECLARE tomado INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    IF tomado = 1 THEN DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones')); END IF;
    RESIGNAL;
  END;
  SELECT GET_LOCK(CONCAT(DATABASE(), ':migraciones'), 0) INTO tomado;
  IF COALESCE(tomado,0) <> 1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Otra migracion esta activa'; END IF;
  IF (SELECT MAX(version) FROM esquema_versiones) <> '002'
     OR (SELECT COUNT(*) FROM esquema_versiones WHERE version='002') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Version previa incorrecta';
  END IF;

  -- Rechazar seriales no canónicas: no renombrar identidades MQTT silenciosamente.
  IF EXISTS(SELECT 1 FROM dispositivos_iot WHERE NOT REGEXP_LIKE(uid,'^[A-Z0-9][A-Z0-9._:-]{0,79}$','c')) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Seriales no canonicas: revisar antes de migrar';
  END IF;


  CREATE TABLE equipos_provisionados (
    uid VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    origen ENUM('real','simulado') NOT NULL,
    credencial_ref VARCHAR(255) NOT NULL,
    firmware VARCHAR(40) NOT NULL,
    creado_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    revocado_en DATETIME(3) NULL,
    UNIQUE KEY uq_equipo_origen(uid,origen),
    CONSTRAINT ck_equipo_uid CHECK(REGEXP_LIKE(uid,'^[A-Z0-9][A-Z0-9._:-]{0,79}$','c')),
    CONSTRAINT ck_equipo_revocado CHECK(revocado_en IS NULL OR revocado_en>=creado_en)
  ) ENGINE=InnoDB;
  INSERT INTO equipos_provisionados(uid,origen,credencial_ref,firmware,revocado_en)
    SELECT uid,origen,credencial_ref,firmware,
      CASE WHEN estado='revocado' THEN CURRENT_TIMESTAMP(3) ELSE NULL END
    FROM dispositivos_iot;
  ALTER TABLE dispositivos_iot
    MODIFY uid VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin NOT NULL COMMENT 'Serial publica canonica, inmutable.',
    ADD CONSTRAINT fk_dispositivo_inventario FOREIGN KEY(uid,origen) REFERENCES equipos_provisionados(uid,origen);
  CREATE TABLE activaciones_equipo (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    equipo_uid VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    token_hash BINARY(32) NOT NULL UNIQUE,
    creada_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    expira_en DATETIME(3) NOT NULL,
    consumida_en DATETIME(3) NULL,
    revocada_en DATETIME(3) NULL,
    consumida_por BIGINT UNSIGNED NULL,
    KEY ix_activacion_equipo(equipo_uid,expira_en),
    CONSTRAINT fk_activacion_equipo FOREIGN KEY(equipo_uid) REFERENCES equipos_provisionados(uid),
    CONSTRAINT fk_activacion_usuario FOREIGN KEY(consumida_por) REFERENCES usuarios(id),
    CONSTRAINT ck_activacion_actor CHECK((consumida_en IS NULL AND consumida_por IS NULL) OR (consumida_en IS NOT NULL AND consumida_por IS NOT NULL)),
    CONSTRAINT ck_activacion_tiempo CHECK(expira_en>creada_en AND (consumida_en IS NULL OR (consumida_en>=creada_en AND consumida_en<expira_en)) AND (revocada_en IS NULL OR revocada_en>=creada_en)),
    CONSTRAINT ck_activacion_final CHECK(consumida_en IS NULL OR revocada_en IS NULL)
  ) ENGINE=InnoDB;

  INSERT INTO esquema_versiones(version,descripcion) VALUES('003','Migracion 003 completada');
  COMMIT;
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_003();
DROP PROCEDURE migrar_003;
