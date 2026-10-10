-- Captura etiquetas tardias sin modificar ni sustituir la alerta original.
-- Requiere 007. Respaldar la base y detener escritores antes de aplicar.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_008()
BEGIN
  DECLARE tomado INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    IF tomado = 1 THEN DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones')); END IF;
    RESIGNAL;
  END;
  SELECT GET_LOCK(CONCAT(DATABASE(), ':migraciones'), 0) INTO tomado;
  IF COALESCE(tomado,0) <> 1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Otra migracion esta activa'; END IF;
  IF (SELECT MAX(version) FROM esquema_versiones) <> '007' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Se requiere version 007';
  END IF;
  CREATE TABLE retroalimentacion_alertas (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    alerta_id BIGINT UNSIGNED NOT NULL,
    usuario_id BIGINT UNSIGNED NOT NULL,
    etiqueta VARCHAR(32) NOT NULL,
    evidencia_json JSON NOT NULL,
    fecha_utc DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY ix_feedback_alerta_fecha(alerta_id,fecha_utc,id),
    CONSTRAINT fk_feedback_alerta FOREIGN KEY(alerta_id) REFERENCES alertas(id) ON DELETE RESTRICT,
    CONSTRAINT fk_feedback_usuario FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE RESTRICT,
    CONSTRAINT ck_feedback_etiqueta CHECK(etiqueta IN ('fuga_confirmada','uso_normal','falla_sensor','falso_positivo','indeterminado'))
  ) ENGINE=InnoDB;
  INSERT INTO esquema_versiones(version,descripcion)
    VALUES('008','Retroalimentacion de eventos de alerta sin sobrescribir predicciones');
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_008();
DROP PROCEDURE migrar_008;
