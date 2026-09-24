// Integration UI in real headless Chrome; API fixtures, no real account mutations.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http'),os=require('node:os');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),profile=fs.mkdtempSync(path.join(os.tmpdir(),'yaku-browser-'));
let role='administrador',requests=[],browser,socket,server,expire=0;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const fixture=(p,m)=>{
 if(p==='/api/v1/auth/web/login')return {access_token:'test-access',usuario:{nombre:'Ana',email:'ana@example.test'}};
 if(p==='/api/v1/organizaciones')return {datos:[{id:'1',nombre:'Casa <script>',mi_rol:role}],siguiente_cursor:null};
 if(p==='/api/v1/organizaciones/1/instalaciones')return {datos:[{id:'2',nombre:'Piloto',activo:true}],siguiente_cursor:null};
 if(p==='/api/v1/organizaciones/1/instalaciones/2/reservorios')return {datos:[{id:'3',nombre:'Tanque',capacidad_l:'1000',altura_util_cm:'100',activo:true}],siguiente_cursor:null};
 if(p==='/api/v1/organizaciones/1/instalaciones/2/dispositivos')return {datos:[{id:'4',uid:'SIM-TEST',origen:'simulado',estado:'alta',ultima_comunicacion:null}],siguiente_cursor:null};
 if(p.startsWith('/api/v1/analytics/'))return {datos:[]};
 return {datos:[],siguiente_cursor:null};
};
async function main(){
 server=http.createServer(async(req,res)=>{
  const url=new URL(req.url,'http://localhost');
  if(url.pathname.startsWith('/api/')){let body='';for await(const c of req)body+=c;requests.push({path:url.pathname,method:req.method,body,authorization:req.headers.authorization,csrf:req.headers['x-csrf-token']});res.setHeader('Content-Type','application/json');if(url.pathname==='/api/v1/auth/logout'){res.writeHead(204);res.end();return;}if(url.pathname==='/api/v1/perfil'&&expire>0){expire--;res.writeHead(401);res.end('{}');return;}if(url.pathname==='/api/v1/auth/web/refresh'){await wait(100);res.end(JSON.stringify({access_token:'renewed'}));return;}res.end(JSON.stringify(fixture(url.pathname,req.method)));return;}
  const name=url.pathname==='/'?'portal.html':url.pathname.slice(1);
  if(!['portal.html','portal.js','portal.css'].includes(name)){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(path.join(root,name)));
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const chrome=process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe';
 browser=spawn(chrome,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
 const portFile=path.join(profile,'DevToolsActivePort');
 for(let i=0;i<100&&!fs.existsSync(portFile);i++)await wait(100);
 assert.ok(fs.existsSync(portFile),'Chrome debug endpoint');
 const port=fs.readFileSync(portFile,'utf8').split('\n')[0];
 const page=await (await fetch(`http://127.0.0.1:${port}/json/new?http://127.0.0.1:${server.address().port}/`,{method:'PUT'})).json();
 socket=new WebSocket(page.webSocketDebuggerUrl);await new Promise(r=>socket.addEventListener('open',r,{once:true}));
 let id=0;const pending=new Map();socket.addEventListener('message',event=>{const msg=JSON.parse(event.data);if(msg.id){const p=pending.get(msg.id);pending.delete(msg.id);msg.error?p.reject(msg.error):p.resolve(msg.result);}});
 const call=(method,params={})=>new Promise((resolve,reject)=>{pending.set(++id,{resolve,reject});socket.send(JSON.stringify({id,method,params}));});
 const evaluate=async expression=>{const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));return result.result.value;};
 const until=async expression=>{for(let i=0;i<100;i++){if(await evaluate(expression))return;await wait(50);}throw new Error('Timed out: '+expression);};
 await until("typeof portal!=='undefined'");
 const login=async()=>{await evaluate(`document.querySelector('[data-action=login] [name=email]').value='ana@example.test';document.querySelector('[data-action=login] [name=password]').value='example-password';document.querySelector('[data-action=login]').requestSubmit()`);await until("portal.orgs.length===1 && !portal.busy");await evaluate("$('org').value='1';$('org').dispatchEvent(new Event('change'))");await until("$('installation').options.length===2");await evaluate("$('installation').value='2';$('installation').dispatchEvent(new Event('change'))");await until("!!document.querySelector('[data-action=analytics]')");};
 await login();
 assert.equal(await evaluate("$('org').textContent.includes('Casa <script>')"),true);
 await evaluate("document.querySelector('[data-action=analytics]').requestSubmit()");await until("$('analysis').textContent.includes('Historial insuficiente') && !portal.busy");
 assert.equal(await evaluate("portal.report.length"),0);
 await evaluate("document.querySelector('[data-tab=inventory]').click()");await until("!!document.querySelector('[data-action=reservoir]')");
 await evaluate("document.querySelector('[data-edit-kind=reservorios]').click()");
 assert.equal(await evaluate("document.querySelector('[data-action=reservoir] [name=nombre]').value"),'Tanque');
 await evaluate("document.querySelector('[data-action=reservoir] [name=nombre]').value='Tanque actualizado';document.querySelector('[data-action=reservoir]').requestSubmit()");await until("!portal.busy");
 assert.ok(requests.some(r=>r.method==='PATCH'&&r.path.endsWith('/reservorios/3')&&JSON.parse(r.body).capacidad_l==='1000'));
 await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await evaluate('window.scrollTo(0,0)');
 assert.equal(await evaluate('document.documentElement.scrollWidth<=window.innerWidth'),true);
 const out=path.resolve(root,'../outputs/hito13');fs.mkdirSync(out,{recursive:true});
 let shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'portal-mobile.png'),Buffer.from(shot.data,'base64'));
 await call('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
 shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'portal-desktop.png'),Buffer.from(shot.data,'base64'));
 await evaluate("$('logout').click()");await until('portal.token===null');
 assert.equal(await evaluate("$('content').innerHTML"),'');
 role='lector';await login();await evaluate("document.querySelector('[data-tab=inventory]').click()");await until("$('content').textContent.includes('Tanque')");
 assert.equal(await evaluate("!!document.querySelector('[data-action=reservoir]')"),false);
 assert.equal(await evaluate("!!document.querySelector('[data-deactivate]')"),false);
 assert.ok(requests.filter(r=>r.path.includes('/instalaciones')).every(r=>r.authorization==='Bearer test-access'));
 assert.equal(await evaluate("localStorage.length+sessionStorage.length"),0);
 expire=2;await evaluate("document.cookie='csrf_token=test-csrf; Path=/';Promise.all([api('/perfil'),api('/perfil')])");
 assert.equal(requests.filter(r=>r.path==='/api/v1/auth/web/refresh').length,1);
 assert.equal(requests.find(r=>r.path==='/api/v1/auth/web/refresh').csrf,'test-csrf');
 assert.equal(await evaluate('portal.token'),'renewed');
 console.log('OK Chrome: login, scope, empty analytics, admin edit, read-only role, logout, escaping, mobile layout.');
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>{socket?.close();browser?.kill();server?.close();});
