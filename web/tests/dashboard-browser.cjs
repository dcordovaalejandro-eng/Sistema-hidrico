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
    '/api/v1/organizaciones/1/instalaciones/2/sensores':[{id:'5',dispositivo_id:'4',punto_id:'6',canal:'nivel',tipo:'nivel',activo:true,monitoreo_habilitado:true}],
    '/api/v1/organizaciones/1/instalaciones/2/puntos':[{id:'6',nombre:'Punto',funcion:'nivel',reservorio_id:'3',activo:true}],
    '/api/v1/organizaciones/1/instalaciones/2/configuraciones':[{id:'9',version:1,vigente_desde:'2026-01-01T00:00:00Z',parametros:{reglas:[],analytics:{}}}],
    '/api/v1/organizaciones/1/instalaciones/2/sensores/5/calibraciones':[{id:'10',version:1,vigente_desde:'2026-01-01T00:00:00Z',vigente_hasta:null,parametros:{factor:1}}],
  };
  return {datos:rows[pathname]||[],siguiente_cursor:null};
};
async function main(){
  server=http.createServer(async(req,res)=>{const url=new URL(req.url,'http://localhost'),pathname=url.pathname;
    if(pathname==='/axe.min.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync(path.join(__dirname,'node_modules','axe-core','axe.min.js')));return;}
    if(pathname.startsWith('/api/')){let body='';for await(const chunk of req)body+=chunk;requests.push({pathname,search:url.search,method:req.method,body});res.setHeader('Content-Type','application/json');
      if(pathname==='/api/v1/auth/web/refresh'){res.end(JSON.stringify({access_token:'token',usuario:{id:'7',nombre:'Ana',email:'ana@example.com'}}));return;}
      if(req.method!=='GET'){res.end(req.method==='DELETE'?'':JSON.stringify({id:'99'}));return;}
      if(pathname==='/api/v1/analytics/overview'){res.end(JSON.stringify({
        estado:'disponible',instalacion_id:'2',origen:url.searchParams.get('origen')||'real',patrones:[],alertas:[],
        predicciones:[{variable:'consumo_l',punto_id:'6',sensor_id:'5',horizonte:24,estimado:42,
          limite_inferior:20,limite_superior:64,intervalo_metodo:'banda_heuristica_no_calibrada',
          modelo:'baseline-horario-v1',metricas:{mae:4,mae_baseline:5,muestras_evaluacion:12,promocion_candidato:"baseline_conservado",mejora_relativa_mae_candidato:0.05,sesgo_relativo_candidato:0.02},
          historial:[{fecha:'2026-01-01T00:00:00Z',valor:40}],
          serie:[{fecha_estimada:'2026-01-02T00:00:00Z',estimado:42,limite_inferior:20,limite_superior:64}]}]
      }));return;}
      if(pathname==='/api/v1/analytics/incidents'){res.end(JSON.stringify({datos:[{
        id:'77',tipo:'nivel_bajo',nivel:'preventiva',mensaje:'Descenso sostenido del nivel',estado:'abierta',
        dispositivo_id:'4',punto_id:'6',evidencia:{muestras:5},creada_en:'2026-10-09T10:00:00Z',cerrada_en:null
      }],limite:20,offset:0}));return;}
      if(pathname==='/api/v1/analytics/incidents/77/feedback'&&req.method==='GET'){
        res.end(JSON.stringify({datos:[],limite:10,offset:0}));return;}
      if(pathname.startsWith('/api/v1/analytics/')){res.end(JSON.stringify({datos:[],patrones:[],predicciones:[],estado:'historial insuficiente',alertas:[],riesgos:[]}));return;}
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
  const loadAxe=async()=>{await evaluate("new Promise((resolve,reject)=>{const s=document.createElement('script');s.src='/axe.min.js';s.onload=resolve;s.onerror=reject;document.head.append(s)})");};
  const auditWcag=async label=>{
    const violations=await evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}).then(r=>r.violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))})))");
    assert.deepEqual(violations,[],`WCAG 2.1 AA violations in ${label}: ${JSON.stringify(violations)}`);
  };
  const assertNamedControls=async()=>{
    const {nodes}=await call('Accessibility.getFullAXTree');
    const unnamed=nodes.filter(node=>['button','link','textbox','combobox'].includes(node.role?.value)&&!node.name?.value);
    assert.deepEqual(unnamed.map(node=>node.role.value),[],'Interactive controls must have accessible names.');
  };
  const pressTab=async(shift=false)=>{
    await call('Input.dispatchKeyEvent',{type:'rawKeyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,shiftKey:shift});
    await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,shiftKey:shift});
  };
  for(let i=0;i<120&&!await evaluate("!!document.querySelector('[data-dashboard-action=calibration]')");i++)await wait(50);
  assert.equal(await evaluate("location.pathname"),'/dashboard/configuraciones');
  assert.equal(await evaluate("!!document.querySelector('[data-dashboard-action=invite]')&&!!document.querySelector('[data-dashboard-action=configuration]')"),true);
  assert.equal(await evaluate("document.body.textContent.includes('Tanque')&&document.body.textContent.includes('Calibraciones')"),true);
  await loadAxe();await auditWcag('configuracion Spanish light');
  await evaluate("(()=>{const f=document.querySelector('[data-dashboard-action=calibration]');f.elements.sensor_id.value='5';f.elements.vigente_desde.value='2026-10-01T12:00';f.elements.metodo.value='Comparacion con patron';f.elements.patron_referencia.value='STD-FLOW-001';f.elements.proxima_calibracion.value='2027-10-01';f.elements.factor.value='1';f.elements.offset.value='0';f.elements.minimo.value='0';f.elements.maximo.value='100';f.elements.incertidumbre.value='0.2';f.requestSubmit()})()");
  for(let i=0;i<100&&!requests.some(item=>item.method==='POST'&&item.pathname.endsWith('/sensores/5/calibraciones'));i++)await wait(50);
  const calibrationRequest=requests.find(item=>item.method==='POST'&&item.pathname.endsWith('/sensores/5/calibraciones'));
  assert.ok(calibrationRequest);
  assert.deepEqual(JSON.parse(calibrationRequest.body).parametros.trazabilidad,{metodo:'Comparacion con patron',patron_referencia:'STD-FLOW-001',proxima_calibracion:'2027-10-01'});
  await evaluate("window.prompt=()=> 'operador';document.querySelector('[data-member-role]').click()");await wait(200);
  assert.ok(requests.some(item=>item.method==='PATCH'&&item.pathname.endsWith('/miembros/7')&&JSON.parse(item.body).rol==='operador'));
  assert.equal(await evaluate("localStorage.getItem('token')===null&&sessionStorage.length===0"),true);
  await evaluate("document.querySelector('.brand').click()");
  for(let i=0;i<100&&!await evaluate("location.pathname==='/dashboard'&&!!document.querySelector('.nav-link.active')");i++)await wait(50);
  for(let i=0;i<100&&!await evaluate("!!document.getElementById('language-toggle')");i++)await wait(50);
  assert.equal(await evaluate("document.documentElement.lang"),'es');
  await evaluate("document.getElementById('language-toggle').click()");
  assert.equal(await evaluate("document.documentElement.lang"),'en');
  for(let i=0;i<100&&!await evaluate("!!document.querySelector('.analytics-charts small')");i++)await wait(50);
  for(let i=0;i<100&&!await evaluate("!!document.querySelector('[data-incident-feedback]')");i++)await wait(50);
  assert.equal(await evaluate("document.querySelector('.analytics-charts small').textContent"),'Indicative interval - uncalibrated heuristic band');
  assert.equal(await evaluate("document.querySelector('.nav-link.active').textContent.trim()"),'Overview');
  await loadAxe();await auditWcag('dashboard English light');
  assert.equal(await evaluate("document.querySelector('.analytics-hero h2').textContent"),'Data for a more sustainable future.');
  assert.equal(await evaluate("document.querySelector('.incident-feedback-form label').textContent.includes('Observed outcome')"),true);
  assert.equal(await evaluate("document.getElementById('connection-status').textContent"),'Installation 2 · Real data');
  assert.equal(await evaluate("document.querySelector('#analytics-filters [name=origin]').value"),'real');
  await evaluate("(()=>{const f=document.getElementById('analytics-filters');f.elements.origin.value='simulado';f.requestSubmit()})()");
  for(let i=0;i<100&&!await evaluate("document.getElementById('connection-status').textContent==='Installation 2 · Simulated data'");i++)await wait(50);
  assert.ok(requests.some(item=>item.pathname==='/api/v1/analytics/overview'&&new URLSearchParams(item.search).get('origen')==='simulado'));
  assert.equal(await evaluate("document.querySelector('.analytics-hero .eyebrow').textContent"),'YAKU INSIGHT · SIMULATED DATA');
  assert.ok(await evaluate("document.querySelector('.analytics-hero p').textContent.includes('Read-only simulated scenario')"));
  await evaluate("(()=>{const f=document.getElementById('analytics-filters');f.elements.origin.value='real';f.requestSubmit()})()");
  for(let i=0;i<100&&!await evaluate("document.getElementById('connection-status').textContent==='Installation 2 · Real data'");i++)await wait(50);
  assert.equal(await evaluate("document.getElementById('date-label').textContent===new Date().toLocaleDateString('en-US',{dateStyle:'long'})"),true);
  await evaluate("document.getElementById('theme-toggle').click()");
  assert.equal(await evaluate("document.documentElement.dataset.theme"),'dark');
  await auditWcag('dashboard English dark');
  assert.equal(await evaluate("getComputedStyle(document.body).backgroundColor"),'rgb(14, 24, 34)');
  assert.equal(await evaluate("document.getElementById('theme-toggle').getAttribute('aria-pressed')"),'true');
  await evaluate("document.getElementById('theme-toggle').click()");
  assert.equal(await evaluate("document.documentElement.dataset.theme"),'light');
  assert.equal(await evaluate("getComputedStyle(document.body).backgroundColor"),'rgb(247, 247, 247)');
  await auditWcag('dashboard English light after theme change');
  await evaluate("document.getElementById('theme-toggle').click()");
  assert.equal(await evaluate("document.querySelector('#analytics-alert-filters option[value=activa]').textContent"),'Active alerts');
  await evaluate("(()=>{const f=document.querySelector('[data-incident-feedback]');f.elements.etiqueta.value='falso_positivo';f.elements.nota.value='InspecciÃ³n sin fuga';f.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));return true})()");
  for(let i=0;i<100&&!requests.some(item=>item.method==='POST'&&item.pathname.endsWith('/incidents/77/feedback'));i++)await wait(50);
  const feedbackRequest=requests.find(item=>item.method==='POST'&&item.pathname.endsWith('/incidents/77/feedback'));
  assert.ok(feedbackRequest);
  assert.deepEqual(JSON.parse(feedbackRequest.body),{etiqueta:'falso_positivo',evidencia:{nota:'InspecciÃ³n sin fuga'}});
  assert.ok((await evaluate("document.getElementById('analytics-alert-list').textContent")).includes('No alerts for this query'));
  await evaluate("document.querySelector('.profile').click()");
  for(let i=0;i<100&&!await evaluate("!!document.querySelector('[data-dashboard-action=profile]')");i++)await wait(50);
  assert.equal(await evaluate("document.documentElement.lang"),'en');
  assert.equal(await evaluate("document.querySelector('[data-dashboard-action=profile] h3').textContent"),'My account');
  await loadAxe();await auditWcag('account English dark');
  assert.equal(await evaluate("document.querySelector('[data-dashboard-action=password] button').textContent"),'Update password');
  assert.equal(await evaluate("getComputedStyle(document.querySelector('[data-dashboard-action=profile]')).backgroundColor"),'rgb(23, 38, 53)');
  assert.ok((await evaluate("document.body.textContent")).includes('Yes'));
  await assertNamedControls();
  await evaluate("document.querySelector('.brand').click()");
  for(let i=0;i<100&&!await evaluate("document.querySelector('.analytics-hero h2')?.textContent==='Data for a more sustainable future.'");i++)await wait(50);
  for(let i=0;i<100&&!await evaluate("!!document.querySelector('.analytics-charts small')");i++)await wait(50);
  await evaluate("document.getElementById('language-toggle').click()");
  assert.equal(await evaluate("document.documentElement.lang"),'es');
  assert.equal(await evaluate("document.querySelector('.analytics-charts small').textContent"),'Intervalo orientativo - banda heuristica no calibrada');
  assert.equal(await evaluate("document.querySelector('.analytics-hero h2').textContent"),'Datos para un futuro más sostenible.');
  await loadAxe();await auditWcag('dashboard Spanish dark');
  await evaluate("document.getElementById('theme-toggle').click()");await auditWcag('dashboard Spanish light');await evaluate("document.getElementById('theme-toggle').click()");
  assert.equal(await evaluate("document.getElementById('connection-status').textContent"),'Instalación 2 · Datos reales');
  assert.equal(await evaluate("document.getElementById('date-label').textContent===new Date().toLocaleDateString('es-PE',{dateStyle:'long'})"),true);
  assert.equal(await evaluate("document.querySelector('#analytics-alert-filters option[value=activa]').textContent"),'Activas');
  assert.ok((await evaluate("document.getElementById('analytics-alert-list').textContent")).includes('Sin alertas en esta consulta'));
  await evaluate("document.querySelector('.profile').click()");
  for(let i=0;i<100&&!await evaluate("!!document.querySelector('[data-dashboard-action=profile]')");i++)await wait(50);
  assert.equal(await evaluate("document.querySelector('[data-dashboard-action=password] button').textContent"),'Actualizar contraseña');
  assert.equal(await evaluate("document.documentElement.dataset.theme"),'dark');
  assert.ok((await evaluate("document.body.textContent")).includes('Sí'));
  await evaluate("document.querySelector('.brand').click()");
  for(let i=0;i<100&&!await evaluate("location.pathname==='/dashboard'&&!!document.querySelector('.nav-link.active')");i++)await wait(50);
  await evaluate("document.getElementById('language-toggle').click();location.reload()");
  for(let i=0;i<120&&!await evaluate("!!document.documentElement&&document.documentElement.lang==='en'&&!!document.getElementById('language-toggle')");i++)await wait(50);
  for(let i=0;i<120&&!await evaluate("!!document.querySelector('.nav-link.active')");i++)await wait(50);
  assert.equal(await evaluate("document.querySelector('.nav-link.active').textContent.trim()"),'Overview');
  assert.equal(await evaluate("document.documentElement.dataset.theme"),'dark');
  await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  assert.equal(await evaluate("window.innerWidth"),390);
  assert.equal(await evaluate("document.getElementById('language-toggle').getBoundingClientRect().width>0&&document.getElementById('menu-toggle').getBoundingClientRect().width>0"),true);
  await assertNamedControls();
  await loadAxe();await auditWcag('dashboard English dark mobile');
  await evaluate('document.activeElement.blur()');
  for(let i=0;i<8;i++){
    await pressTab();
    const state=await evaluate("({tag:document.activeElement.tagName,name:document.activeElement.getAttribute('aria-label')||document.activeElement.textContent.trim(),outline:getComputedStyle(document.activeElement).outlineStyle,outlineWidth:getComputedStyle(document.activeElement).outlineWidth})");
    assert.notEqual(state.tag,'BODY',`Keyboard focus must reach a control on Tab ${i+1}.`);
    assert.notEqual(state.outline,'none',`Focused control must expose a visible focus indicator on Tab ${i+1}: ${JSON.stringify(state)}`);
    assert.notEqual(state.outlineWidth,'0px');
  }
  await evaluate("location.href='/dashboard/configuraciones'");
  for(let i=0;i<120&&!await evaluate("location.pathname==='/dashboard/configuraciones'&&!!document.querySelector('[data-dashboard-action=configuration]')");i++)await wait(50);
  await loadAxe();await auditWcag('configuracion English dark mobile');
  assert.equal(await evaluate("document.querySelector('[data-sensor-monitor=\"5\"]').textContent"),'Disable monitoring');
  await evaluate("window.confirm=message=>message.includes('excluded from analytics, alerts, and control decisions');window.prompt=()=> 'Routine sensor maintenance';document.querySelector('[data-sensor-monitor=\"5\"]').click()");
  for(let i=0;i<100&&!requests.some(item=>item.method==='PATCH'&&item.pathname.endsWith('/sensores/5/monitoreo'));i++)await wait(50);
  const monitorRequest=requests.find(item=>item.method==='PATCH'&&item.pathname.endsWith('/sensores/5/monitoreo'));
  assert.ok(monitorRequest);
  assert.deepEqual(JSON.parse(monitorRequest.body),{habilitado:false,motivo:'Routine sensor maintenance',confirmado:true});
  console.log('OK Chrome: dashboard real integra monitoreo de sensores, feedback de incidentes, cuenta, miembros, inventario, calibraciones y configuracion accesible.');
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{socket?.close();browser?.kill();server?.close();});
