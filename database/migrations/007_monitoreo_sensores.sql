-- Separar el ciclo de vida del sensor de su inclusion en analitica y alertas.
-- Requiere 006. Respaldar la base y detener escritores antes de aplicar.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_007()
BEGIN
  DECLARE tomado INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    IF tomado = 1 THEN DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones')); END IF;
    RESIGNAL;
  END;
  SELECT GET_LOCK(CONCAT(DATABASE(), ':migraciones'), 0) INTO tomado;
  IF COALESCE(tomado,0) <> 1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Otra migracion esta activa'; END IF;
  IF (SELECT MAX(version) FROM esquema_versiones) <> '006' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Se requiere version 006';
  END IF;
  ALTER TABLE sensores ADD COLUMN monitoreo_habilitado BOOLEAN NOT NULL DEFAULT TRUE
    COMMENT 'Controla analitica y alertas; no elimina la ingesta diagnostica.';
  ALTER TABLE mediciones ADD COLUMN monitoreo_habilitado_en_captura BOOLEAN NOT NULL DEFAULT TRUE
    COMMENT 'Snapshot al recibir; evita reutilizar lecturas diagnosticas si se reactiva el monitoreo.';
  IF (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE()
      AND table_name='sensores' AND column_name='monitoreo_habilitado') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Verificacion de columna fallida';
  END IF;
  IF (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE()
      AND table_name='mediciones' AND column_name='monitoreo_habilitado_en_captura') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Verificacion de snapshot fallida';
  END IF;
  INSERT INTO esquema_versiones(version,descripcion)
    VALUES('007','Monitoreo separado del estado fisico del sensor');
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_007();
DROP PROCEDURE migrar_007;
