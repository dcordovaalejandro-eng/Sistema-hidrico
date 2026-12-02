// Base PostgreSQL local para presentaciones sin servicios externos.
// PGlite (PostgreSQL embebido) en memoria: cada arranque parte de un esquema
// limpio; local/seed_demo.py carga después los datos de demostración.
// Escucha solo en 127.0.0.1. No usar para datos reales.
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import net from 'node:net';
import { PGlite } from '@electric-sql/pglite';
import { PGLiteSocketServer } from '@electric-sql/pglite-socket';

const directory = path.dirname(fileURLToPath(import.meta.url));
const schemaPath = path.resolve(directory, '..', '001_schema.sql');
const port = Number(process.env.LOCAL_DB_PORT || '55432');

const inUse = await new Promise((resolve) => {
  const probe = net.connect({ host: '127.0.0.1', port }, () => { probe.destroy(); resolve(true); });
  probe.on('error', () => resolve(false));
});
if (inUse) {
  process.stderr.write(`El puerto ${port} ya está en uso: la base local probablemente ya está encendida.\n`);
  process.exit(1);
}

const database = new PGlite();
await database.exec(await readFile(schemaPath, 'utf8'));
// Una sola conexión: con varias, pglite-socket mezcla respuestas del protocolo.
// FastAPI se inicia con DB_POOL_SIZE=1 y encola las peticiones.
const server = new PGLiteSocketServer({ db: database, host: '127.0.0.1', port, maxConnections: 1 });
await server.start();
process.stdout.write(`LOCAL_DB_READY 127.0.0.1:${port}\n`);

let closing = false;
async function shutdown() {
  if (closing) return;
  closing = true;
  await server.stop();
  await database.close();
  process.exit(0);
}
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
