-- Ejecutar tras 004 sobre fixture_001.sql. No usar en datos reales.
DELIMITER $$
CREATE PROCEDURE comprobar(IN condicion BOOLEAN, IN etiqueta VARCHAR(120))
BEGIN
 IF condicion IS NULL OR condicion=FALSE THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT=etiqueta; END IF;
 SELECT CONCAT('PASS ',etiqueta);
END$$
CREATE PROCEDURE esperar_error(IN consulta TEXT, IN esperado INT, IN etiqueta VARCHAR(120))
BEGIN
 DECLARE obtenido INT DEFAULT 0;
 SET @consulta_prueba=consulta;
 PREPARE prueba_stmt FROM @consulta_prueba;
 BEGIN
   DECLARE CONTINUE HANDLER FOR SQLEXCEPTION GET DIAGNOSTICS CONDITION 1 obtenido=MYSQL_ERRNO;
   EXECUTE prueba_stmt;
 END;
 DEALLOCATE PREPARE prueba_stmt;
 IF obtenido<>esperado THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT=etiqueta; END IF;
 SELECT CONCAT('PASS ',etiqueta);
END$$
DELIMITER ;
START TRANSACTION;
CALL comprobar((SELECT COUNT(*)=39 FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE'),'39 tablas');
CALL comprobar((SELECT GROUP_CONCAT(version ORDER BY version)='001,002,003,004' FROM esquema_versiones),'versiones secuenciales');
CALL comprobar((SELECT valor=2.5 FROM mediciones WHERE id=1),'historico conservado');
CALL comprobar((SELECT origen='simulado' AND tipo='consumo' FROM alertas WHERE id=1),'origen alerta migrado');
CALL comprobar((SELECT actor_servicio='historico_no_identificado' FROM auditoria WHERE id=1),'actor historico explicito');
CALL comprobar((SELECT COUNT(*)=2 FROM equipos_provisionados),'inventario reconstruido');
CALL comprobar((SELECT COUNT(*)=0 FROM activaciones_equipo),'no se activan equipos existentes');
CALL comprobar((SELECT email_verificado_en IS NULL FROM usuarios WHERE id=1),'no se inventa correo verificado');
CALL esperar_error('INSERT INTO sesiones_usuario VALUES (''sesion-test'',1,''web'',''2026-01-02'',''2026-01-01'',NULL)',3819,'sesion caducidad invalida');
CALL esperar_error('INSERT INTO sesiones_usuario VALUES (''sesion-test'',999,''web'',''2026-01-01'',''2026-01-02'',NULL)',1452,'sesion usuario inexistente');
CALL esperar_error('INSERT INTO invitaciones_organizacion(organizacion_id,rol_id,invitado_por,email_destino,token_hash,creada_en,expira_en,aceptada_en) VALUES(1,1,1,''x@example.invalid'',UNHEX(SHA2(''x'',256)),''2026-01-01'',''2026-01-03'',''2026-01-02'')',3819,'invitacion sin actor');
CALL esperar_error('UPDATE equipos_provisionados SET uid=''minuscula'' WHERE uid=''TEST-B''',3819,'serial no canonica');
CALL esperar_error('UPDATE dispositivos_iot SET origen=''real'' WHERE id=2',1452,'origen contra inventario');
CALL esperar_error('INSERT INTO sensores(instalacion_id,dispositivo_id,punto_id,canal,tipo) VALUES(1,1,2,''ajeno'',''caudal'')',1452,'sensor punto de otra instalacion');
CALL esperar_error('UPDATE mensajes_iot SET origen=''real'' WHERE id=1',1452,'mensaje origen distinto');
CALL esperar_error('INSERT INTO mensajes_iot(dispositivo_id,boot_id,secuencia,capturado_en,schema_version,tipo,reloj_valido,origen,cuerpo_json) SELECT dispositivo_id,boot_id,secuencia,capturado_en,schema_version,tipo,reloj_valido,origen,cuerpo_json FROM mensajes_iot WHERE id=1',1062,'mensaje duplicado');
CALL esperar_error('UPDATE mediciones SET valor=NULL WHERE id=1',3819,'lectura valida sin valor');
CALL esperar_error('UPDATE mediciones SET magnitud=''contador_l'' WHERE id=1',3819,'contador sin epoca');
CALL esperar_error('UPDATE mediciones SET valor=-1 WHERE id=1',3819,'lectura negativa');
CALL esperar_error('UPDATE mensajes_iot SET capturado_en=NULL WHERE id=1',3819,'reloj valido sin fecha');
CALL esperar_error('UPDATE alertas SET dispositivo_id=2 WHERE id=1',1452,'alerta dispositivo ajeno');
CALL esperar_error('UPDATE alertas SET estado=''resuelta'' WHERE id=1',3819,'cierre sin fecha');
CALL esperar_error('UPDATE auditoria SET actor_servicio=NULL WHERE id=1',3819,'auditoria sin actor');
CALL esperar_error('INSERT INTO limites_intentos VALUES(UNHEX(SHA2(''limite'',256)),''2026-01-02'',1,NULL,''2026-01-01'')',3819,'limite ventana invalida');

UPDATE mensajes_iot SET reloj_valido=FALSE,capturado_en=NULL WHERE id=1;
UPDATE mediciones SET capturado_en=NULL WHERE id=1;
CALL comprobar((SELECT capturado_en IS NULL AND recibido_en IS NOT NULL FROM mensajes_iot WHERE id=1),'fecha desconocida sin perder recepcion');
INSERT INTO alertas(instalacion_id,nivel,mensaje,dedup_key,tipo,origen,evidencia_json)
VALUES(1,'informativa','Contexto de origen de prueba','fixture-1','test','real',JSON_OBJECT('fixture',true));
CALL comprobar((SELECT COUNT(*)=2 FROM alertas WHERE dedup_key='fixture-1'),'episodios separados por origen');
INSERT INTO sesiones_usuario VALUES('sesion-valida',1,'android','2026-01-01','2026-01-03',NULL);
INSERT INTO renovaciones_sesion(sesion_id,token_hash,emitida_en,expira_en)
VALUES('sesion-valida',UNHEX(SHA2('token-test',256)),'2026-01-01','2026-01-02');
CALL esperar_error('INSERT INTO renovaciones_sesion(sesion_id,token_hash,emitida_en,expira_en) SELECT sesion_id,token_hash,emitida_en,expira_en FROM renovaciones_sesion',1062,'hash renovacion unico');
SAVEPOINT antes_alerta;
UPDATE alertas SET estado='reconocida' WHERE id=1;
INSERT INTO auditoria(organizacion_id,usuario_id,accion,entidad,entidad_id,detalle_json) VALUES(1,1,'reconocer','alertas','1',JSON_OBJECT('fixture',true));
ROLLBACK TO SAVEPOINT antes_alerta;
CALL comprobar((SELECT estado='abierta' FROM alertas WHERE id=1) AND (SELECT COUNT(*)=1 FROM auditoria),'rollback alerta y auditoria');
ROLLBACK;
DROP PROCEDURE comprobar;
DROP PROCEDURE esperar_error;
