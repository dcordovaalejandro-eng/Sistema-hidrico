-- Migración 004; requiere 003. Detener aplicaciones/escritores y respaldar antes.
-- No reejecutar tras fallo parcial: ver database/README.md. No contiene DROP TABLE.
SET NAMES utf8mb4;
SET time_zone = '+00:00';
DELIMITER $$
CREATE PROCEDURE migrar_004()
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
  IF (SELECT MAX(version) FROM esquema_versiones) <> '003'
     OR (SELECT COUNT(*) FROM esquema_versiones WHERE version='003') <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Version previa incorrecta';
  END IF;

  IF EXISTS(
    SELECT 1 FROM alertas a
    LEFT JOIN anomalias n ON n.id=a.anomalia_id
    LEFT JOIN predicciones p ON p.id=a.prediccion_id
    WHERE (n.origen IS NULL AND p.origen IS NULL)
       OR (n.origen IS NOT NULL AND p.origen IS NOT NULL AND n.origen<>p.origen)
  ) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Alertas con origen ambiguo: resolver con evidencia antes de migrar';
  END IF;


  ALTER TABLE mensajes_iot
    MODIFY capturado_en DATETIME(3) NULL COMMENT 'Tiempo reportado; NULL si desconocido.',
    ADD CONSTRAINT ck_mensaje_reloj CHECK(reloj_valido=FALSE OR capturado_en IS NOT NULL);
  ALTER TABLE mediciones MODIFY capturado_en DATETIME(3) NULL COMMENT 'NULL si lectura sin fecha fiable.';
  ALTER TABLE alertas
    ADD COLUMN tipo VARCHAR(50) NULL,
    ADD COLUMN origen ENUM('real','simulado') NULL,
    ADD COLUMN dispositivo_id BIGINT UNSIGNED NULL,
    ADD COLUMN punto_id BIGINT UNSIGNED NULL,
    ADD COLUMN evidencia_json JSON NULL;
  UPDATE alertas a
    LEFT JOIN anomalias n ON n.id=a.anomalia_id
    LEFT JOIN predicciones p ON p.id=a.prediccion_id
    SET a.origen=COALESCE(n.origen,p.origen),
        a.tipo=CASE WHEN n.id IS NOT NULL THEN n.tipo ELSE 'prediccion_historica' END,
        a.punto_id=COALESCE(n.punto_id,p.punto_id),
        a.evidencia_json=JSON_OBJECT('schema_version',1,'migracion','004',
          'anomalia_id',a.anomalia_id,'prediccion_id',a.prediccion_id);
  ALTER TABLE alertas
    MODIFY tipo VARCHAR(50) NOT NULL,
    MODIFY origen ENUM('real','simulado') NOT NULL,
    MODIFY evidencia_json JSON NOT NULL,
    DROP INDEX uq_alertas_1,
    ADD UNIQUE KEY uq_alertas_origen(instalacion_id,origen,dedup_key),
    ADD CONSTRAINT fk_alerta_dispositivo FOREIGN KEY(dispositivo_id,instalacion_id) REFERENCES dispositivos_iot(id,instalacion_id),
    ADD CONSTRAINT fk_alerta_punto FOREIGN KEY(punto_id,instalacion_id) REFERENCES puntos_medicion(id,instalacion_id);
  ALTER TABLE auditoria
    MODIFY organizacion_id BIGINT UNSIGNED NULL COMMENT 'NULL solo para eventos de plataforma.',
    ADD COLUMN actor_servicio VARCHAR(80) NULL;
  UPDATE auditoria SET actor_servicio='historico_no_identificado' WHERE usuario_id IS NULL;
  ALTER TABLE auditoria ADD CONSTRAINT ck_auditoria_actor CHECK(
    (usuario_id IS NOT NULL AND actor_servicio IS NULL) OR
    (usuario_id IS NULL AND actor_servicio IS NOT NULL AND CHAR_LENGTH(TRIM(actor_servicio))>0));
  CREATE TABLE estado_procesamiento (
    tarea VARCHAR(60) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    instalacion_id BIGINT UNSIGNED NOT NULL,
    origen ENUM('real','simulado') NOT NULL,
    cursor_json JSON NOT NULL,
    version_proceso VARCHAR(40) NOT NULL,
    actualizado_en DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    PRIMARY KEY(tarea,instalacion_id,origen),
    CONSTRAINT fk_proceso_instalacion FOREIGN KEY(instalacion_id) REFERENCES instalaciones(id)
  ) ENGINE=InnoDB;
  IF (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE')<>39 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Se esperaban 39 tablas; revisar antes de registrar version';
  END IF;

  INSERT INTO esquema_versiones(version,descripcion) VALUES('004','Migracion 004 completada');
  COMMIT;
  DO RELEASE_LOCK(CONCAT(DATABASE(), ':migraciones'));
END$$
DELIMITER ;
CALL migrar_004();
DROP PROCEDURE migrar_004;
