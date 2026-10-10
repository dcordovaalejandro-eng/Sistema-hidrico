-- Actualiza un esquema PostgreSQL 006 existente antes de desplegar el backend 007.
-- No descarta alertas: limpia solo el campo probabilístico inventado por la heurística.
BEGIN;
SET LOCAL TIME ZONE 'UTC';
SELECT pg_advisory_xact_lock(hashtext('sistema_hidrico:migraciones'));

DO $$
BEGIN
  IF (SELECT MAX(version) FROM esquema_versiones) <> '006' THEN
    RAISE EXCEPTION 'Se requiere esquema PostgreSQL 006 para aplicar 007';
  END IF;
END;
$$;

ALTER TABLE alertas_predictivas ALTER COLUMN probabilidad DROP NOT NULL;

UPDATE alertas_predictivas
SET probabilidad = NULL,
    detalle_json = jsonb_set(
      jsonb_set(detalle_json, '{probabilidad}', 'null'::jsonb, true),
      '{probabilidad_metodo}', '"no_disponible_sin_calibracion"'::jsonb, true)
WHERE detalle_json->>'probabilidad_metodo' IS DISTINCT FROM 'calibrada';

INSERT INTO esquema_versiones(version, descripcion)
VALUES ('007', 'Probabilidad de alertas no disponible sin calibración.');
COMMIT;
