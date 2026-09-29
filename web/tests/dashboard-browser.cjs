const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http'),os=require('node:os');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),profile=fs.mkdtempSync(path.join(os.tmpdir(),'yaku-dashboard-'));
let browser,socket,server,requests=[];const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const page=pathname=>{
  const rows={
    '/api/v1/organizaciones':[{id:'1',nombre:'Casa',mi_rol:'administrador'}],
    '/api/v1/organizaciones/1/instalaciones':[{id:'2',nombre:'Piloto',sector_id:'1',activo:true}],
    '/api/v1/catalogos/sectores':[{id:'1',nombre:'Residencial'}],
    '/api/v1/organizaciones/1/miembros':[{usuario_id:'7',nombre:'Ana',rol:'administrador',activo:true}],
    '/api/v1/organizaciones/1/invitaciones':[{id:'8',email_destino:'invitado@example.com',rol:'lector',estado:'pendiente',expira_en:'2026-10-01T00:00:00Z'}],
    '/api/v1/organizaciones/1/instalaciones/2/reservorios':[{id:'3',nombre:'Tanque',capacidad_l:'1000',altura_util_cm:'100',geometria:{schema_version:1,tipo:'seccion_constante'},activo:true}],
    '/api/v1/organizaciones/1/instalaciones/2/dispositivos':[{id:'4',uid:'REAL-TEST',estado:'alta'}],
    '/api/v1/organizaciones/1/instalaciones/2/sensores':[{id:'5',dispositivo_id:'4',punto_id:'6',canal:'nivel',tipo:'nivel',activo:true}],
    '/api/v1/organizaciones/1/instalaciones/2/puntos':[{id:'6',nombre:'Punto',funcion:'nivel',reservorio_id:'3',activo:true}],
    '/api/v1/organizaciones/1/instalaciones/2/configuraciones':[{id:'9',version:1,vigente_desde:'2026-01-01T00:00:00Z',parametros:{reglas:[],analytics:{}}}],
    '/api/v1/organizaciones/1/instalaciones/2/sensores/5/calibraciones':[{id:'10',version:1,vigente_desde:'2026-01-01T00:00:00Z',vigente_hasta:null,parametros:{factor:1}}],
  };
  return {datos:rows[pathname]||[],siguiente_cursor:null};
};
async function main(){
  server=http.createServer(async(req,res)=>{const url=new URL(req.url,'http://localhost'),pathname=url.pathname;
    if(pathname.startsWith('/api/')){let body='';for await(const chunk of req)body+=chunk;requests.push({pathname,method:req.method,body});res.setHeader('Content-Type','application/json');
      if(pathname==='/api/v1/auth/web/refresh'){res.end(JSON.stringify({access_token:'token',usuario:{id:'7',nombre:'Ana',email:'ana@example.com'}}));return;}
      if(req.method!=='GET'){res.end(req.method==='DELETE'?'':JSON.stringify({id:'99'}));return;}
      if(pathname.startsWith('/api/v1/analytics/')){res.end(JSON.stringify({datos:[],patrones:[],estado:'historial insuficiente',riesgos:[]}));return;}
      res.end(JSON.stringify(page(pathname)));return;}
    const name=['/dashboard','/dashboard/configuraciones'].includes(pathname)?'dashboard.html':pathname.slice(1);const file=path.resolve(root,name||'dashboard.html');
    if(!file.startsWith(root+path.sep)||!fs.existsSync(file)){res.writeHead(404);res.end();return;}res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':name.endsWith('.png')?'image/png':'text/html');res.end(fs.readFileSync(file));
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const chrome=process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe';browser=spawn(chrome,['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
  const portFile=path.join(profile,'DevToolsActivePort');for(let i=0;i<100&&!fs.existsSync(portFile);i++)await wait(100);assert.ok(fs.existsSync(portFile));const port=fs.readFileSync(portFile,'utf8').split('\n')[0];
  const tab=await (await fetch(`http://127.0.0.1:${port}/json/new?http://127.0.0.1:${server.address().port}/dashboard/configuraciones`,{method:'PUT'})).json();socket=new WebSocket(tab.webSocketDebuggerUrl);await new Promise(resolve=>socket.addEventListener('open',resolve,{once:true}));
  let id=0;const pending=new Map();socket.addEventListener('message',event=>{const message=JSON.parse(event.data);if(message.id){const job=pending.get(message.id);pending.delete(message.id);message.error?job.reject(message.error):job.resolve(message.result);}});const call=(method,params={})=>new Promise((resolve,reject)=>{pending.set(++id,{resolve,reject});socket.send(JSON.stringify({id,method,params}));});
  const evaluate=async expression=>{const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));return result.result.value;};
  for(let i=0;i<120&&!await evaluate("!!document.querySelector('[data-dashboard-action=calibration]')");i++)await wait(50);
  assert.equal(await evaluate("location.pathname"),'/dashboard/configuraciones');
  assert.equal(await evaluate("!!document.querySelector('[data-dashboard-action=invite]')&&!!document.querySelector('[data-dashboard-action=configuration]')"),true);
  assert.equal(await evaluate("document.body.textContent.includes('Tanque')&&document.body.textContent.includes('Calibraciones')"),true);
  await evaluate("window.prompt=()=> 'operador';document.querySelector('[data-member-role]').click()");await wait(200);
  assert.ok(requests.some(item=>item.method==='PATCH'&&item.pathname.endsWith('/miembros/7')&&JSON.parse(item.body).rol==='operador'));
  assert.equal(await evaluate("localStorage.length+sessionStorage.length"),0);
  console.log('OK Chrome: dashboard real integra cuenta, miembros, invitaciones, inventario, calibraciones y configuración.');
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{socket?.close();browser?.kill();server?.close();});
