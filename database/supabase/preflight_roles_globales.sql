-- Diagnostico de solo lectura para preparar el cambio de roles por organizacion
-- al modelo de cuentas globales definido en PLAN_DE_ACCION.md.
-- Ejecutar sobre una copia PostgreSQL 006 y revisar cada fila antes de migrar.
-- No infiere propietarios, mezcla cuentas ni cambia datos.
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

-- Conteo de administradores activos y candidatos por organizacion. Un unico
-- candidato es solo una pista para revision; nunca se asigna como propietario.
SELECT o.id AS organizacion_id, o.tipo,
       COUNT(*) FILTER (WHERE m.activo=TRUE AND u.activo=TRUE AND r.codigo='administrador') AS administradores_activos,
       ARRAY_AGG(m.usuario_id ORDER BY m.usuario_id)
         FILTER (WHERE m.activo=TRUE AND u.activo=TRUE AND r.codigo='administrador') AS candidatos_usuario_id
FROM organizaciones o
LEFT JOIN membresias m ON m.organizacion_id=o.id
LEFT JOIN usuarios u ON u.id=m.usuario_id
LEFT JOIN roles r ON r.id=m.rol_id
WHERE o.activo=TRUE
GROUP BY o.id,o.tipo
ORDER BY o.id;

-- Cuentas con relaciones simultaneas hogar/organizacion. La migracion debe
-- detenerse hasta resolverlas con el propietario del dato.
SELECT u.id AS usuario_id,
       ARRAY_AGG(DISTINCT o.tipo ORDER BY o.tipo) AS tipos_organizacion,
       ARRAY_AGG(DISTINCT o.id ORDER BY o.id) AS organizaciones_id
FROM usuarios u
JOIN membresias m ON m.usuario_id=u.id AND m.activo=TRUE
JOIN organizaciones o ON o.id=m.organizacion_id AND o.activo=TRUE
WHERE u.activo=TRUE
GROUP BY u.id
HAVING COUNT(DISTINCT CASE WHEN o.tipo='hogar' THEN 'domestico' ELSE 'organizacion' END) > 1
ORDER BY u.id;

-- Usuarios asociados a varias organizaciones empresariales. Revisar si son
-- cuentas compartidas o datos heredados; no elegir una como titular por conteo.
SELECT u.id AS usuario_id,
       ARRAY_AGG(DISTINCT o.id ORDER BY o.id) AS organizaciones_id
FROM usuarios u
JOIN membresias m ON m.usuario_id=u.id AND m.activo=TRUE
JOIN organizaciones o ON o.id=m.organizacion_id AND o.activo=TRUE AND o.tipo<>'hogar'
WHERE u.activo=TRUE
GROUP BY u.id
HAVING COUNT(DISTINCT o.id) > 1
ORDER BY u.id;

-- Cuentas sin relacion vigente: el tipo de cuenta y la propiedad requieren
-- seleccion explicita del usuario, no inferencia durante la migracion.
SELECT u.id AS usuario_id
FROM usuarios u
WHERE u.activo=TRUE AND NOT EXISTS (
  SELECT 1 FROM membresias m JOIN organizaciones o ON o.id=m.organizacion_id
  WHERE m.usuario_id=u.id AND m.activo=TRUE AND o.activo=TRUE)
ORDER BY u.id;

-- Roles heredados que requieren mapeo documentado. No confundirlos con roles
-- globales ni elevar una cuenta a administrador/superadministrador.
SELECT r.codigo AS rol_heredado, COUNT(*) AS membresias_activas
FROM membresias m
JOIN roles r ON r.id=m.rol_id
JOIN usuarios u ON u.id=m.usuario_id AND u.activo=TRUE
JOIN organizaciones o ON o.id=m.organizacion_id AND o.activo=TRUE
WHERE m.activo=TRUE
GROUP BY r.codigo
ORDER BY r.codigo;

ROLLBACK;
