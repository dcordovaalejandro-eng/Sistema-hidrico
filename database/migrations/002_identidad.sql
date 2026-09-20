-- Migración 002; requiere 001. Detener aplicaciones/escritores y respaldar antes.
-- No reejecutar tras fallo parcial: ver database/README.md. No contiene DROP TABLE.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_002()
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
  IF (SELECT MAX(version) FROM esquema_versiones) <> '001'
     OR (SELECT COUNT(*) FROM esquema_versiones WHERE version='001') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Version previa incorrecta';
  END IF;


  CREATE TABLE sesiones_usuario (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    usuario_id BIGINT UNSIGNED NOT NULL,
    cliente ENUM('web','android') NOT NULL,
    creada_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    expira_en DATETIME(3) NOT NULL,
    revocada_en DATETIME(3) NULL,
    KEY ix_sesion_usuario(usuario_id,revocada_en,expira_en),
    CONSTRAINT fk_sesion_usuario FOREIGN KEY(usuario_id) REFERENCES usuarios(id),
    CONSTRAINT ck_sesion_tiempo CHECK(expira_en>creada_en AND (revocada_en IS NULL OR revocada_en>=creada_en))
  ) ENGINE=InnoDB;
  CREATE TABLE renovaciones_sesion (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    sesion_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    token_hash BINARY(32) NOT NULL UNIQUE,
    emitida_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    expira_en DATETIME(3) NOT NULL,
    consumida_en DATETIME(3) NULL,
    KEY ix_renovacion_sesion(sesion_id,consumida_en),
    CONSTRAINT fk_renovacion_sesion FOREIGN KEY(sesion_id) REFERENCES sesiones_usuario(id),
    CONSTRAINT ck_renovacion_tiempo CHECK(expira_en>emitida_en AND (consumida_en IS NULL OR (consumida_en>=emitida_en AND consumida_en<expira_en)))
  ) ENGINE=InnoDB;
  CREATE TABLE desafios_cuenta (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    usuario_id BIGINT UNSIGNED NOT NULL,
    proposito ENUM('verificar_email','recuperar_password') NOT NULL,
    email_destino VARCHAR(254) NOT NULL,
    token_hash BINARY(32) NOT NULL UNIQUE,
    creado_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    expira_en DATETIME(3) NOT NULL,
    consumido_en DATETIME(3) NULL,
    revocado_en DATETIME(3) NULL,
    KEY ix_desafio_usuario(usuario_id,proposito,expira_en),
    CONSTRAINT fk_desafio_usuario FOREIGN KEY(usuario_id) REFERENCES usuarios(id),
    CONSTRAINT ck_desafio_tiempo CHECK(expira_en>creado_en AND (consumido_en IS NULL OR (consumido_en>=creado_en AND consumido_en<expira_en)) AND (revocado_en IS NULL OR revocado_en>=creado_en)),
    CONSTRAINT ck_desafio_final CHECK(consumido_en IS NULL OR revocado_en IS NULL)
  ) ENGINE=InnoDB;
  CREATE TABLE invitaciones_organizacion (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    organizacion_id BIGINT UNSIGNED NOT NULL,
    rol_id BIGINT UNSIGNED NOT NULL,
    invitado_por BIGINT UNSIGNED NOT NULL,
    email_destino VARCHAR(254) NOT NULL,
    token_hash BINARY(32) NOT NULL UNIQUE,
    creada_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    expira_en DATETIME(3) NOT NULL,
    aceptada_en DATETIME(3) NULL,
    revocada_en DATETIME(3) NULL,
    aceptada_por BIGINT UNSIGNED NULL,
    KEY ix_invitacion_destino(organizacion_id,email_destino,expira_en),
    CONSTRAINT fk_invitacion_org FOREIGN KEY(organizacion_id) REFERENCES organizaciones(id),
    CONSTRAINT fk_invitacion_rol FOREIGN KEY(rol_id) REFERENCES roles(id),
    CONSTRAINT fk_invitacion_emisor FOREIGN KEY(invitado_por) REFERENCES usuarios(id),
    CONSTRAINT fk_invitacion_receptor FOREIGN KEY(aceptada_por) REFERENCES usuarios(id),
    CONSTRAINT ck_invitacion_actor CHECK((aceptada_en IS NULL AND aceptada_por IS NULL) OR (aceptada_en IS NOT NULL AND aceptada_por IS NOT NULL)),
    CONSTRAINT ck_invitacion_tiempo CHECK(expira_en>creada_en AND (aceptada_en IS NULL OR (aceptada_en>=creada_en AND aceptada_en<expira_en)) AND (revocada_en IS NULL OR revocada_en>=creada_en)),
    CONSTRAINT ck_invitacion_final CHECK(aceptada_en IS NULL OR revocada_en IS NULL)
  ) ENGINE=InnoDB;
  CREATE TABLE limites_intentos (
    clave_hash BINARY(32) PRIMARY KEY,
    ventana_inicio DATETIME(3) NOT NULL,
    intentos INT UNSIGNED NOT NULL DEFAULT 0,
    bloqueado_hasta DATETIME(3) NULL,
    expira_en DATETIME(3) NOT NULL,
    KEY ix_limite_expiracion(expira_en),
    CONSTRAINT ck_limite_tiempo CHECK(expira_en>ventana_inicio AND (bloqueado_hasta IS NULL OR (bloqueado_hasta>=ventana_inicio AND bloqueado_hasta<=expira_en)))
  ) ENGINE=InnoDB;
  ALTER TABLE usuarios ADD COLUMN email_verificado_en DATETIME(3) NULL;

  INSERT INTO esquema_versiones(version,descripcion) VALUES('002','Migracion 002 completada');
  COMMIT;
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_002();
DROP PROCEDURE migrar_002;
