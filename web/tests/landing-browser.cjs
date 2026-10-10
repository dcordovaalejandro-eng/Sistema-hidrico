const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const os = require('node:os');
const {spawn} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'yaku-landing-'));
let browser, server, socket;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
async function main(){
  server = http.createServer(async (req,res) => {
    const pathname = new URL(req.url, 'http://localhost').pathname;
    if(pathname==='/demo.html'||pathname==='/demo'){
      res.writeHead(302,{Location:'/dashboard?origen=simulado'});res.end();return;
    }
    if(pathname==='/api/v1/auth/web/login'){
      let body='';for await(const chunk of req)body+=chunk;
      if(JSON.parse(body).email==='ana@example.test'){
        res.setHeader('Content-Type','application/json');
        res.setHeader('Set-Cookie','csrf_token=test-csrf; Path=/; SameSite=Strict');
        res.end(JSON.stringify({access_token:'initial',usuario:{nombre:'Ana'}}));return;
      }
      res.writeHead(404);res.end();return;
    }
    if(pathname==='/api/v1/auth/web/refresh'){
      res.setHeader('Content-Type','application/json');
      res.end(JSON.stringify({access_token:'restored',usuario:{nombre:'Ana'}}));return;
    }
    if(pathname==='/api/v1/organizaciones'){
      res.setHeader('Content-Type','application/json');
      res.end(JSON.stringify({datos:[],siguiente_cursor:null}));return;
    }
    const name = pathname === '/' ? 'index.html' : ['/dashboard','/dashboard/configuraciones'].includes(pathname)?'dashboard.html':decodeURIComponent(pathname.slice(1));
    const file = path.resolve(root, name);
    if(!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()){
      res.writeHead(404);res.end();return;
    }
    res.setHeader('Content-Type', name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':name.endsWith('.png')?'image/png':name.endsWith('.webp')?'image/webp':'text/html');
    res.end(fs.readFileSync(file));
  });
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const chrome = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
  browser = spawn(chrome,['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
  const portFile = path.join(profile,'DevToolsActivePort');
  for(let i=0;i<100&&!fs.existsSync(portFile);i++)await wait(100);
  assert.ok(fs.existsSync(portFile),'Chrome debug endpoint');
  const port = fs.readFileSync(portFile,'utf8').split('\n')[0];
  const page = await (await fetch(`http://127.0.0.1:${port}/json/new?http://127.0.0.1:${server.address().port}/`,{method:'PUT'})).json();
  socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(resolve => socket.addEventListener('open',resolve,{once:true}));
  let id=0;const pending=new Map();
  socket.addEventListener('message',event=>{const message=JSON.parse(event.data);if(message.id){const task=pending.get(message.id);pending.delete(message.id);message.error?task.reject(message.error):task.resolve(message.result);}});
  const call=(method,params={})=>new Promise((resolve,reject)=>{pending.set(++id,{resolve,reject});socket.send(JSON.stringify({id,method,params}));});
  const evalJS=async expression=>{const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));return result.result.value;};
  for(const [label,width,height] of [['desktop',1440,900],['mobile',390,844]]){
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:label==='mobile'});
    for(let i=0;i<100&&!await evalJS('!!document.querySelector("#landing-login")&&!!document.querySelector("#site-nav")');i++)await wait(50);
    await evalJS('window.scrollTo(0,0)');
    await wait(200);
    const metrics=await evalJS('({width:innerWidth,scroll:document.documentElement.scrollWidth,login:!!document.querySelector("#landing-login"),nav:!!document.querySelector("#site-nav")})');
    assert.ok(metrics.scroll<=metrics.width,`${label}: horizontal overflow ${JSON.stringify(metrics)}`);
    assert.ok(metrics.login&&metrics.nav,`${label}: required content ${JSON.stringify(metrics)}`);
    const shot=await call('Page.captureScreenshot',{format:'png'});
    fs.writeFileSync(path.join(os.tmpdir(),`yaku-landing-${label}.png`),Buffer.from(shot.data,'base64'));
    if(label==='desktop'){
      await evalJS('window.scrollTo(0,850)');await wait(800);
      const sections=await call('Page.captureScreenshot',{format:'png'});
      fs.writeFileSync(path.join(os.tmpdir(),'yaku-landing-sections.png'),Buffer.from(sections.data,'base64'));
    }
  }
  await evalJS("document.querySelector('#menu-toggle').click()");
  assert.equal(await evalJS("document.querySelector('#menu-toggle').getAttribute('aria-expanded')"),'true');
  await evalJS("document.querySelector('#site-nav a').click()");
  assert.equal(await evalJS("document.querySelector('#menu-toggle').getAttribute('aria-expanded')"),'false');
  await evalJS("document.querySelector('#login-email').value='test@example.com';document.querySelector('#login-password').value='password';document.querySelector('#landing-login').requestSubmit()");
  for(let i=0;i<40&&!await evalJS("document.querySelector('#login-status').textContent.includes('aún no está conectado')");i++)await wait(50);
  assert.ok(await evalJS("document.querySelector('#login-status').textContent.includes('aún no está conectado')"));
  await evalJS("document.querySelector('#login-email').value='ana@example.test';document.querySelector('#login-password').value='password';document.querySelector('#landing-login').requestSubmit()");
  for(let i=0;i<80&&!await evalJS("location.pathname==='/dashboard' && !!document.querySelector('.dashboard-onboarding')");i++)await wait(50);
  assert.ok(await evalJS("location.pathname==='/dashboard' && document.querySelector('.dashboard-onboarding').textContent.includes('Configura tu sistema')"));
  assert.equal(await evalJS("document.querySelector('.dashboard-onboarding a').getAttribute('href')"),'/dashboard/configuraciones');
  await evalJS("document.querySelector('.dashboard-onboarding a').click()");
  for(let i=0;i<80&&!await evalJS("location.pathname==='/dashboard/configuraciones' && !!document.querySelector('[data-dashboard-action=organization]')");i++)await wait(50);
  assert.ok(await evalJS("!!document.querySelector('[data-dashboard-action=profile]') && !!document.querySelector('[data-dashboard-action=password]')"));
  assert.equal(await evalJS('localStorage.length+sessionStorage.length'),0);
  await evalJS("location.assign('/demo.html')");
  for(let i=0;i<60&&!await evalJS("location.pathname==='/dashboard'&&new URLSearchParams(location.search).get('origen')==='simulado'&&!!document.querySelector('.dashboard-onboarding')");i++)await wait(50);
  assert.ok(await evalJS("location.pathname==='/dashboard'&&new URLSearchParams(location.search).get('origen')==='simulado'"));
  assert.equal(await evalJS("!!document.querySelector('.demo-banner')"),false);
  assert.ok(await evalJS("document.documentElement.scrollWidth<=window.innerWidth"));
  console.log('OK Chrome: landing desktop/móvil, sesión autenticada y ruta de demostración al dashboard normal con origen simulado.');
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{socket?.close();browser?.kill();server?.close();});
