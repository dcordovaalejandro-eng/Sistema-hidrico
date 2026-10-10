BEGIN;
SET LOCAL TIME ZONE 'UTC';
SELECT pg_advisory_xact_lock(hashtext('sistema_hidrico:migraciones'));
DO $$
BEGIN
  IF (SELECT MAX(version) FROM esquema_versiones) <> '007' THEN
    RAISE EXCEPTION 'Se requiere esquema PostgreSQL 007';
  END IF;
  IF EXISTS (SELECT 1 FROM information_schema.columns
      WHERE table_schema='public' AND table_name='sensores' AND column_name='monitoreo_habilitado') THEN
    RAISE EXCEPTION 'La columna monitoreo_habilitado ya existe; inspeccionar estado antes de continuar';
  END IF;
END $$;
ALTER TABLE sensores ADD COLUMN monitoreo_habilitado BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE mediciones ADD COLUMN monitoreo_habilitado_en_captura BOOLEAN NOT NULL DEFAULT TRUE;
INSERT INTO esquema_versiones(version,descripcion)
VALUES ('008','Monitoreo separado del estado fisico del sensor');
DO $$
BEGIN
  IF (SELECT COUNT(*) FROM sensores WHERE monitoreo_habilitado IS DISTINCT FROM TRUE) <> 0 THEN
    RAISE EXCEPTION 'Verificacion de valor inicial de monitoreo fallida';
  END IF;
  IF (SELECT COUNT(*) FROM mediciones WHERE monitoreo_habilitado_en_captura IS DISTINCT FROM TRUE) <> 0 THEN
    RAISE EXCEPTION 'Verificacion de snapshot inicial de monitoreo fallida';
  END IF;
END $$;
COMMIT;
