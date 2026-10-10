const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const os = require('node:os');
const {spawn} = require('node:child_process');

const root = path.resolve(__dirname, '..');
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'yaku-public-a11y-'));
const routes = ['/', '/historia-empresa.html', '/como-funciona.html', '/solicitar-acceso.html',
  '/recuperar-password.html', '/restablecer-password.html', '/verificar-email.html'];
let browser, server, socket;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

async function main() {
  server = http.createServer((req, res) => {
    const pathname = new URL(req.url, 'http://localhost').pathname;
    if (pathname === '/axe.min.js') {
      res.setHeader('Content-Type', 'text/javascript');
      res.end(fs.readFileSync(path.join(__dirname, 'node_modules', 'axe-core', 'axe.min.js')));
      return;
    }
    const name = pathname === '/' ? 'index.html' : decodeURIComponent(pathname.slice(1));
    const file = path.resolve(root, name);
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      res.writeHead(404); res.end(); return;
    }
    res.setHeader('Content-Type', name.endsWith('.css') ? 'text/css' : name.endsWith('.js') ? 'text/javascript' : 'text/html');
    res.end(fs.readFileSync(file));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const chromeLog = path.join(profile, 'chrome.stderr.log');
  const logHandle = fs.openSync(chromeLog, 'w');
  browser = spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    ['--headless=new', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'],
    {stdio: ['ignore', 'ignore', logHandle]});
  fs.closeSync(logHandle);
  const portFile = path.join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !fs.existsSync(portFile); i++) await wait(100);
  assert.ok(fs.existsSync(portFile), `Chrome debug endpoint${fs.existsSync(chromeLog) ? ': ' + fs.readFileSync(chromeLog, 'utf8') : ''}`);
  const port = fs.readFileSync(portFile, 'utf8').split('\n')[0];
  const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, {method: 'PUT'})).json();
  socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise(resolve => socket.addEventListener('open', resolve, {once: true}));
  let id = 0;
  const pending = new Map();
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (!message.id) return;
    const task = pending.get(message.id); pending.delete(message.id);
    message.error ? task.reject(message.error) : task.resolve(message.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    pending.set(++id, {resolve, reject}); socket.send(JSON.stringify({id, method, params}));
  });
  const evaluate = async expression => {
    const result = await call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  for (const route of routes) {
    await call('Page.navigate', {url: `http://127.0.0.1:${server.address().port}${route}`});
    const expectedPath = route === '/' ? '/' : route;
    for (let i = 0; i < 100 && await evaluate(`location.pathname !== ${JSON.stringify(expectedPath)} || document.readyState !== 'complete'`); i++) await wait(50);
    assert.equal(await evaluate('location.pathname'), expectedPath, `loaded route ${route}`);
    const translatedHeading = {
      '/solicitar-acceso.html': 'Create account',
      '/recuperar-password.html': 'Recover access',
      '/restablecer-password.html': 'Reset password',
      '/verificar-email.html': 'Verify email',
    }[route];
    if (translatedHeading) {
      assert.equal(await evaluate("!!document.getElementById('language-toggle')"), true, `language toggle on ${route}`);
      await evaluate("document.getElementById('language-toggle').click()");
      assert.equal(await evaluate('document.documentElement.lang'), 'en', `English locale on ${route}`);
      assert.equal(await evaluate("document.querySelector('.recovery-header h1').textContent.trim()"), translatedHeading);
      assert.ok((await evaluate('document.title')).includes('Yaku Insight ·'), `localized title on ${route}`);
      await evaluate("document.getElementById('notice').textContent='Procesando…'");
      for (let i = 0; i < 20 && await evaluate("document.getElementById('notice').textContent.trim() !== 'Working…'"); i++) await wait(25);
      assert.equal(await evaluate("document.getElementById('notice').textContent.trim()"), 'Working…', `translated live status on ${route}`);
    }
    await evaluate("new Promise((resolve,reject)=>{const s=document.createElement('script');s.src='/axe.min.js';s.onload=resolve;s.onerror=reject;document.head.append(s)})");
    const locales = translatedHeading ? ['en', 'es'] : ['es'];
    for (const locale of locales) {
      if (await evaluate('document.documentElement.lang') !== locale) {
        await evaluate("document.getElementById('language-toggle').click()");
        assert.equal(await evaluate('document.documentElement.lang'), locale, `locale ${locale} on ${route}`);
      }
      for (const [viewport, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844]]) {
        await call('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor: 1, mobile: viewport === 'mobile'});
        const violations = await evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}).then(r=>r.violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))})))");
        assert.deepEqual(violations, [], `WCAG 2.1 AA violations at ${route} (${locale}, ${viewport}): ${JSON.stringify(violations)}`);
        assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'), `horizontal overflow at ${route} (${locale}, ${viewport})`);
        console.log(`OK WCAG 2.1 AA ${route} (${locale}, ${viewport})`);
      }
    }
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; })
  .finally(async () => {
    socket?.close(); server?.close();
    if (browser) {
      const exited = new Promise(resolve => browser.once('exit', resolve));
      browser.kill(); await exited;
    }
    for (let attempt = 0; attempt < 8; attempt++) {
      try { fs.rmSync(profile, {recursive: true, force: true, maxRetries: 3, retryDelay: 200}); break; }
      catch (error) {
        if (!['EPERM', 'EBUSY', 'ENOTEMPTY'].includes(error.code) || attempt === 7) {
          console.warn(`Temporary Chrome profile retained at ${profile}: ${error.message}`);
          break;
        }
        await wait(250);
      }
    }
  });
