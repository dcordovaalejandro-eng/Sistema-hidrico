-- Fixture exclusivamente simulado; usar solo en bases de prueba nuevas.
INSERT INTO organizaciones(id,nombre,tipo) VALUES(1,'PRUEBA HOGAR','hogar'),(2,'PRUEBA UNIVERSIDAD','institucion');
INSERT INTO usuarios(id,nombre,email,password_hash) VALUES(1,'Usuario de prueba','prueba@example.invalid','NO_ES_UN_HASH_DE_LOGIN');
INSERT INTO instalaciones(id,organizacion_id,sector_id,nombre) VALUES(1,1,1,'Instalacion A'),(2,2,1,'Instalacion B');
INSERT INTO puntos_medicion(id,instalacion_id,nombre,funcion) VALUES(1,1,'Punto A','suministro'),(2,2,'Punto B','suministro');
INSERT INTO dispositivos_iot(id,instalacion_id,uid,credencial_ref,firmware,origen)
VALUES(1,1,'TEST-A','test:no-secret','test','simulado'),(2,2,'TEST-B','test:no-secret','test','simulado');
INSERT INTO sensores(id,instalacion_id,dispositivo_id,punto_id,canal,tipo) VALUES(1,1,1,1,'flujo','caudal');
INSERT INTO mensajes_iot(id,dispositivo_id,boot_id,secuencia,capturado_en,schema_version,tipo,reloj_valido,origen,cuerpo_json)
VALUES(1,1,'00000000-0000-0000-0000-000000000001',1,'2026-01-01',1,'telemetria',TRUE,'simulado',JSON_OBJECT('fixture',true));
INSERT INTO mediciones(id,mensaje_id,dispositivo_id,sensor_id,capturado_en,magnitud,valor,calidad)
VALUES(1,1,1,1,'2026-01-01','caudal_lmin',2.5,'valida');
INSERT INTO anomalias(id,instalacion_id,punto_id,inicio_utc,tipo,evidencia_json,origen)
VALUES(1,1,1,'2026-01-01','consumo',JSON_OBJECT('fixture',true),'simulado');
INSERT INTO alertas(id,instalacion_id,anomalia_id,nivel,mensaje,dedup_key)
VALUES(1,1,1,'preventiva','Alerta simulada de fixture','fixture-1');
INSERT INTO auditoria(id,organizacion_id,accion,entidad,entidad_id,detalle_json)
VALUES(1,1,'fixture','alertas','1',JSON_OBJECT('fixture',true));
