import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { PGlite } from '@electric-sql/pglite';
import { PGLiteSocketServer } from '@electric-sql/pglite-socket';

const directory = path.dirname(fileURLToPath(import.meta.url));
const schemaPath = path.resolve(directory, '..', '001_schema.sql');
const port = Number(process.env.PGLITE_TEST_PORT || '55439');
const database = new PGlite();
const server = new PGLiteSocketServer({ db: database, host: '127.0.0.1', port });

await database.exec(await readFile(schemaPath, 'utf8'));
await server.start();
process.stdout.write(`PGLITE_POSTGRES_READY ${port}\n`);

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
