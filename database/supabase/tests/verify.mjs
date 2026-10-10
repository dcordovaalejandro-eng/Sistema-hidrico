import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { PGlite } from '@electric-sql/pglite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sql = async name => readFile(path.join(root, name), 'utf8');
const freshDatabase = async () => {
  const db = new PGlite();
  await db.exec(await sql('001_schema.sql'));
  return db;
};

async function verifyFreshSchema() {
  const db = await freshDatabase();
  try {
    const versions = (await db.query('SELECT version FROM esquema_versiones ORDER BY version')).rows.map(row => row.version);
    assert.deepEqual(versions, ['001', '002', '003', '004', '005', '006', '007', '008', '009']);
    const feedback = (await db.query(`SELECT column_name FROM information_schema.columns
      WHERE table_schema='public' AND table_name='retroalimentacion_alertas' ORDER BY ordinal_position`)).rows;
    assert.deepEqual(feedback.map(row => row.column_name),
      ['id','alerta_id','usuario_id','etiqueta','evidencia_json','fecha_utc']);
    const column = (await db.query(`SELECT is_nullable FROM information_schema.columns
      WHERE table_schema='public' AND table_name='alertas_predictivas' AND column_name='probabilidad'`)).rows[0];
    assert.equal(column.is_nullable, 'YES');
  } finally {
    await db.close();
  }
}

async function verifyUpgrade006To007() {
  const db = await freshDatabase();
  try {
    await db.exec(`DELETE FROM esquema_versiones WHERE version IN ('007','008','009');
      DROP TABLE retroalimentacion_alertas;
      ALTER TABLE sensores DROP COLUMN monitoreo_habilitado;
      ALTER TABLE mediciones DROP COLUMN monitoreo_habilitado_en_captura;
      ALTER TABLE alertas_predictivas ALTER COLUMN probabilidad SET NOT NULL;
      INSERT INTO organizaciones(nombre,tipo) VALUES ('Fixture','hogar');
      INSERT INTO sectores(codigo,nombre) VALUES ('FIXTURE','Fixture');
      INSERT INTO instalaciones(organizacion_id,sector_id,nombre)
        SELECT o.id,s.id,'Fixture' FROM organizaciones o CROSS JOIN sectores s
        WHERE o.nombre='Fixture' AND s.codigo='FIXTURE';
      INSERT INTO analytics_ejecuciones(id,instalacion_id,origen,desde,hasta,modelo,dataset_hash,resultado_json)
        SELECT repeat('a',64),i.id,'real','2026-01-01','2026-01-02','fixture',repeat('b',64),'{}'::jsonb
        FROM instalaciones i WHERE i.nombre='Fixture';
      INSERT INTO alertas_predictivas(id,ejecucion_id,instalacion_id,origen,tipo_alerta,severidad,probabilidad,fecha_estimada,detalle_json)
        SELECT repeat('c',64),repeat('a',64),i.id,'real','nivel_bajo','high',0.85,'2026-01-02',
          '{"probabilidad":0.85,"probabilidad_metodo":"severidad_heuristica","evidencia":{"sensor":"s1"}}'::jsonb
        FROM instalaciones i WHERE i.nombre='Fixture';
      INSERT INTO alertas_predictivas(id,ejecucion_id,instalacion_id,origen,tipo_alerta,severidad,probabilidad,fecha_estimada,detalle_json)
        SELECT repeat('d',64),repeat('a',64),i.id,'real','nivel_bajo','high',0.78,'2026-01-02',
          '{"probabilidad":0.78,"probabilidad_metodo":"calibrada","evidencia":{"sensor":"s2"}}'::jsonb
        FROM instalaciones i WHERE i.nombre='Fixture';`);

    await db.exec(await sql('002_alertas_sin_probabilidad_heuristica.sql'));
    const rows = (await db.query(`SELECT id,probabilidad,detalle_json->>'probabilidad_metodo' AS metodo,
      detalle_json->'evidencia' AS evidencia FROM alertas_predictivas ORDER BY id`)).rows;
    const heuristic = rows.find(row => row.id === 'c'.repeat(64));
    const calibrated = rows.find(row => row.id === 'd'.repeat(64));
    assert.equal(heuristic.probabilidad, null);
    assert.equal(heuristic.metodo, 'no_disponible_sin_calibracion');
    assert.deepEqual(heuristic.evidencia, { sensor: 's1' });
    assert.equal(calibrated.probabilidad, 0.78);
    assert.equal(calibrated.metodo, 'calibrada');
    assert.deepEqual(calibrated.evidencia, { sensor: 's2' });
    assert.deepEqual((await db.query('SELECT version FROM esquema_versiones ORDER BY version')).rows.map(row => row.version),
      ['001', '002', '003', '004', '005', '006', '007']);
    await db.exec(await sql('003_monitoreo_sensores.sql'));
    assert.deepEqual((await db.query('SELECT version FROM esquema_versiones ORDER BY version')).rows.map(row => row.version),
      ['001', '002', '003', '004', '005', '006', '007', '008']);
    const monitoring = (await db.query(`SELECT column_default,is_nullable FROM information_schema.columns
      WHERE table_schema='public' AND table_name='sensores' AND column_name='monitoreo_habilitado'`)).rows[0];
    assert.equal(monitoring.column_default, 'true');
    assert.equal(monitoring.is_nullable, 'NO');
    const snapshot = (await db.query(`SELECT column_default,is_nullable FROM information_schema.columns
      WHERE table_schema='public' AND table_name='mediciones' AND column_name='monitoreo_habilitado_en_captura'`)).rows[0];
    assert.equal(snapshot.column_default, 'true');
    assert.equal(snapshot.is_nullable, 'NO');
    await db.exec(await sql('004_feedback_alertas.sql'));
    assert.deepEqual((await db.query('SELECT version FROM esquema_versiones ORDER BY version')).rows.map(row => row.version),
      ['001', '002', '003', '004', '005', '006', '007', '008', '009']);
  } finally {
    await db.close();
  }
}

async function verifyWrongVersionRollback() {
  const db = await freshDatabase();
  try {
    await assert.rejects(db.exec(await sql('002_alertas_sin_probabilidad_heuristica.sql')), /Se requiere esquema PostgreSQL 006/);
    await db.exec('ROLLBACK');
    const versions = (await db.query('SELECT version FROM esquema_versiones ORDER BY version')).rows.map(row => row.version);
    assert.deepEqual(versions, ['001', '002', '003', '004', '005', '006', '007', '008', '009']);
  } finally {
    await db.close();
  }
}

async function verifyGlobalRolePreflightIsReadOnly() {
  const db = await freshDatabase();
  try {
    await db.exec(`INSERT INTO usuarios(nombre,email,password_hash) VALUES
      ('Mixta','mix@example.test','fixture'),('Segundo','second@example.test','fixture'),
      ('Multi','multi@example.test','fixture'),('Huérfana','orphan@example.test','fixture');
      INSERT INTO organizaciones(nombre,tipo) VALUES
        ('Casa','hogar'),('Empresa A','empresa'),('Empresa B','empresa'),('Empresa C','institucion');
      INSERT INTO membresias(usuario_id,organizacion_id,rol_id)
        SELECT x.usuario_id,x.organizacion_id,r.id FROM
          (VALUES (1,1,'administrador'),(1,2,'administrador'),(2,1,'administrador'),
                  (3,3,'lector'),(3,4,'operador')) AS x(usuario_id,organizacion_id,codigo)
          JOIN roles r ON r.codigo=x.codigo;`);
    const before = (await db.query('SELECT count(*) AS total FROM membresias')).rows[0].total;
    const results = await db.exec(await sql('preflight_roles_globales.sql'));
    const queries = results.slice(2, 7);
    assert.equal(queries.length, 5);
    const organizations = queries[0].rows;
    assert.equal(organizations.length, 4);
    assert.equal(organizations.find(row => row.organizacion_id === 1).administradores_activos, 2);
    assert.equal(organizations.find(row => row.organizacion_id === 2).administradores_activos, 1);
    assert.equal(organizations.find(row => row.organizacion_id === 3).administradores_activos, 0);
    assert(queries[1].rows.some(row => row.usuario_id === 1));
    assert(queries[2].rows.some(row => row.usuario_id === 3));
    assert(queries[3].rows.some(row => row.usuario_id === 4));
    assert.equal((await db.query('SELECT count(*) AS total FROM membresias')).rows[0].total, before);
  } finally {
    await db.close();
  }
}

await verifyFreshSchema();
await verifyUpgrade006To007();
await verifyWrongVersionRollback();
await verifyGlobalRolePreflightIsReadOnly();
console.log('OK Supabase SQL: schema 001-009, upgrades 006-007, 007-008 and 008-009, wrong-version rollback, and global-role preflight read-only fixtures.');
