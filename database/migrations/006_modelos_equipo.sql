-- Requiere 005. Respaldar la base y detener escritores antes de aplicar.
-- El inventario histórico queda sin modelo hasta revisión técnica; no se clasifica por inferencia.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_006()
BEGIN
  DECLARE tomado INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    IF tomado = 1 THEN DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones')); END IF;
    RESIGNAL;
  END;
  SELECT GET_LOCK(CONCAT(DATABASE(), ':migraciones'), 0) INTO tomado;
  IF COALESCE(tomado,0) <> 1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Otra migracion esta activa'; END IF;
  IF (SELECT MAX(version) FROM esquema_versiones) <> '005' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Se requiere version 005';
  END IF;
  CREATE TABLE modelos_prototipo (
    codigo VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    nombre VARCHAR(160) NOT NULL,
    revision_hardware VARCHAR(40) NOT NULL,
    protocolo_version VARCHAR(40) NOT NULL,
    capacidades_json JSON NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT ck_modelo_codigo CHECK(REGEXP_LIKE(codigo,'^[A-Z0-9][A-Z0-9._:-]{0,79}$','c'))
  ) ENGINE=InnoDB;
  ALTER TABLE equipos_provisionados
    ADD COLUMN modelo_codigo VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin NULL,
    ADD CONSTRAINT fk_equipo_modelo FOREIGN KEY (modelo_codigo) REFERENCES modelos_prototipo(codigo);
  IF (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()
      AND table_name='modelos_prototipo') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Verificacion de tabla fallida';
  END IF;
  INSERT INTO esquema_versiones(version,descripcion)
    VALUES('006','Catalogo de modelos fisicos y asociacion con serial provisionada');
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_006();
DROP PROCEDURE migrar_006;
