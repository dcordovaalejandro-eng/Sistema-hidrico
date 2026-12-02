'use strict';

const dashboardState={token:null,user:null,orgs:[],org:'',installations:[],installation:'',role:'',sectors:[],members:[],invites:[],reservoirs:[],devices:[],sensors:[],points:[],calibrations:[],configurations:[],invitationToken:'',loading:true,error:''};
const dashEsc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const csrfToken=()=>document.cookie.split('; ').find(c=>c.startsWith('csrf_token='))?.slice(11);

async function dashboardApi(path,method='GET',body,retry=true){
  const response=await fetch('/api/v1'+path,{method,credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(30000),headers:{...(dashboardState.token?{Authorization:'Bearer '+dashboardState.token}:{}),...(body?{'Content-Type':'application/json'}:{}),...(path==='/auth/web/refresh'&&csrfToken()?{'X-CSRF-Token':decodeURIComponent(csrfToken())}:{})},body:body?JSON.stringify(body):undefined});
  if(response.status===401&&retry&&path!=='/auth/web/refresh'){
    await restoreDashboardSession();
    return dashboardApi(path,method,body,false);
  }
  if(!response.ok){const detail=await response.json().catch(()=>({}));throw new Error(detail.mensaje||({401:'Tu sesión terminó.',403:'No tienes permiso para esta acción.',409:'El recurso ya existe o tiene dependencias.',422:'Revisa los campos ingresados.',503:'Servicio no disponible.'})[response.status]||'No se pudo completar la operación.');}
  return response.status===204?null:response.json();
}
async function restoreDashboardSession(){
  const result=await dashboardApi('/auth/web/refresh','POST',undefined,false);
  dashboardState.token=result.access_token;dashboardState.user=result.usuario;
}
async function dashboardList(path){let rows=[],cursor='';do{const query=path+(path.includes('?')?'&':'?')+'limite=100'+(cursor?'&cursor='+encodeURIComponent(cursor):'');const page=await dashboardApi(query);rows.push(...page.datos);cursor=page.siguiente_cursor||'';if(rows.length>10000)throw new Error('El listado supera el límite permitido.');}while(cursor);return rows;}
function dashboardOrgPath(){return '/organizaciones/'+encodeURIComponent(dashboardState.org);}
function dashboardSitePath(){return dashboardOrgPath()+'/instalaciones/'+encodeURIComponent(dashboardState.installation);}
function dashboardNeedsConfiguration(){return location.pathname==='/dashboard/configuraciones'||location.pathname==='/web/invitacion';}
function syncAnalyticsSession(){
  const requestedOrigin=new URLSearchParams(location.search).get('origen');
  analyticsSession=dashboardState.installation?{api:'',installation:dashboardState.installation,origin:requestedOrigin==='simulado'?'simulado':'real',days:'14',horizon:'24',variable:'',token:dashboardState.token}:null;
  analyticsResult=null;analyticsAlerts=[];if(typeof liveHtml!=='undefined')liveHtml='';analyticsError='';analyticsUpdated=null;alertPage=0;
}
async function loadDashboardContext(preferredOrg='',preferredInstallation=''){
  dashboardState.orgs=await dashboardList('/organizaciones');
  dashboardState.org=dashboardState.orgs.some(o=>o.id===preferredOrg)?preferredOrg:(dashboardState.orgs[0]?.id||'');
  dashboardState.role=dashboardState.orgs.find(o=>o.id===dashboardState.org)?.mi_rol||'';
  dashboardState.installations=dashboardState.org?await dashboardList(dashboardOrgPath()+'/instalaciones'):[];
  dashboardState.installation=dashboardState.installations.some(i=>i.id===preferredInstallation&&i.activo)?preferredInstallation:(dashboardState.installations.find(i=>i.activo)?.id||'');
  syncAnalyticsSession();
  if(dashboardNeedsConfiguration())await loadDashboardConfiguration();
}
async function loadDashboardConfiguration(){
  if(dashboardState.org&&dashboardState.role==='administrador'&&!dashboardState.sectors.length)dashboardState.sectors=await dashboardList('/catalogos/sectores');
  if(dashboardState.org&&dashboardState.role==='administrador'){
    [dashboardState.members,dashboardState.invites]=await Promise.all([dashboardList(dashboardOrgPath()+'/miembros'),dashboardList(dashboardOrgPath()+'/invitaciones')]);
  }else{dashboardState.members=[];dashboardState.invites=[];}
  if(!dashboardState.installation){dashboardState.reservoirs=[];dashboardState.devices=[];dashboardState.sensors=[];dashboardState.points=[];dashboardState.calibrations=[];dashboardState.configurations=[];return;}
  const base=dashboardSitePath();
  [dashboardState.reservoirs,dashboardState.devices,dashboardState.sensors,dashboardState.points,dashboardState.configurations]=await Promise.all([...['reservorios','dispositivos','sensores','puntos'].map(kind=>dashboardList(base+'/'+kind)),dashboardList(base+'/configuraciones')]);
  const calibrationPages=await Promise.all(dashboardState.sensors.map(sensor=>dashboardList(base+'/sensores/'+encodeURIComponent(sensor.id)+'/calibraciones')));
  dashboardState.calibrations=calibrationPages.flatMap((rows,index)=>rows.map(row=>{const trace=row.parametros?.trazabilidad||{};return {...row,sensor:dashboardState.sensors[index].canal,metodo:trace.metodo||'Legado: sin trazabilidad',patron_referencia:trace.patron_referencia||'—',responsable_usuario_id:trace.responsable_usuario_id||'—',resultado:trace.resultado==='registrada_no_verificada'?'Registrada, pendiente de verificación física':trace.resultado||'No registrado',proxima_calibracion:trace.proxima_calibracion||'—',detalle:JSON.stringify(row.parametros)};}));
}
function dashOptions(rows,label='nombre',selected=''){return '<option value="">Seleccionar</option>'+rows.map(row=>`<option value="${dashEsc(row.id)}" ${String(row.id)===String(selected)?'selected':''}>${dashEsc(row[label]||row.uid||row.id)}</option>`).join('');}
function dashTable(rows,columns,actions){return rows.length?`<div class="table-wrap" tabindex="0" role="region" aria-label="Tabla desplazable"><table><thead><tr>${columns.map(([,label])=>`<th>${dashEsc(label)}</th>`).join('')}${actions?'<th>Acciones</th>':''}</tr></thead><tbody>${rows.map(row=>`<tr>${columns.map(([key])=>`<td>${dashEsc(row[key]===true?'Sí':row[key]===false?'No':row[key])}</td>`).join('')}${actions?'<td>'+actions(row)+'</td>':''}</tr>`).join('')}</tbody></table></div>`:'<p class="analytics-empty">Todavía no hay registros.</p>';}
const resourceActions=(kind,row)=>`<button type="button" data-resource-edit="${kind}" data-resource-id="${dashEsc(row.id)}">Editar</button> <button type="button" data-resource-delete="${kind}" data-resource-id="${dashEsc(row.id)}">Desactivar</button>`;
function dashboardEmptyState(){
  const missingOrg=!dashboardState.org;
  return `<section class="card dashboard-onboarding"><span class="eyebrow">PRIMEROS PASOS</span><h2>${missingOrg?'Configura tu sistema hídrico':'Crea tu primera instalación'}</h2><p>${missingOrg?'Aún no tienes una organización. Configúrala para empezar a trabajar con datos reales.':'Tu organización está lista, pero todavía no tiene una instalación activa.'}</p><a class="primary-button" href="/dashboard/configuraciones">Configurar sistema</a></section>`;
}
function dashboardSettingsPage(){
  const admin=dashboardState.role==='administrador';
  const org=dashboardState.orgs.find(o=>o.id===dashboardState.org),site=dashboardState.installations.find(i=>i.id===dashboardState.installation);
  return `<section class="settings-workspace"><div class="analytics-hero"><div><span class="eyebrow">CONFIGURACIÓN</span><h2>Tu sistema, en un solo lugar.</h2><p>Administra cuenta, organización, instalación e inventario sin salir del dashboard.</p></div><button id="dashboard-logout" class="secondary-button">Cerrar sesión</button></div>
    <div id="dashboard-settings-feedback" role="status" aria-live="polite"></div>
    <div class="configuration-grid">
      <form class="card settings" data-dashboard-action="profile"><h3>Mi cuenta</h3><label>Nombre<input name="nombre" required maxlength="160" value="${dashEsc(dashboardState.user?.nombre)}"></label><label>Correo<input value="${dashEsc(dashboardState.user?.email)}" disabled></label><button>Guardar perfil</button></form>
      <form class="card settings" data-dashboard-action="password"><h3>Cambiar contraseña</h3><label>Contraseña actual<input name="password_actual" type="password" required autocomplete="current-password"></label><label>Nueva contraseña (8 caracteres mínimo)<input name="password_nueva" type="password" required minlength="8" maxlength="128" autocomplete="new-password"><meter id="dashboard-password-strength" min="0" max="4" value="0"></meter><small id="dashboard-password-label">Escribe al menos 8 caracteres.</small></label><button>Actualizar contraseña</button></form>
      <form class="card settings" data-dashboard-action="organization"><h3>Nueva organización</h3><label>Nombre<input name="nombre" required maxlength="160"></label><label>Tipo<select name="tipo"><option value="hogar">Hogar</option><option value="empresa">Empresa</option><option value="institucion">Institución</option></select></label><button>Crear organización</button></form>
      <form class="card settings" data-dashboard-action="accept-invite"><h3>Aceptar invitación</h3><label>Código de invitación<input name="token" type="password" required minlength="32" maxlength="512" value="${dashEsc(dashboardState.invitationToken)}"></label><button>Aceptar invitación</button></form>
    </div>
    ${dashboardState.orgs.length?`<section class="card"><h3>Contexto activo</h3><div class="analytics-controls"><label>Organización<select id="dashboard-org">${dashOptions(dashboardState.orgs)}</select></label><label>Instalación<select id="dashboard-installation">${dashOptions(dashboardState.installations)}</select></label></div><p>${org?dashEsc(org.nombre)+' · Rol '+dashEsc(dashboardState.role):'Selecciona una organización.'}</p></section>`:'<section class="card dashboard-callout"><h3>Aún no tienes organización</h3><p>Usa el formulario anterior para crearla; quedarás como administrador.</p></section>'}
    ${dashboardState.org&&admin?`<div class="configuration-grid"><form class="card settings" data-dashboard-action="installation"><h3>Nueva instalación</h3><label>Nombre<input name="nombre" required maxlength="160"></label><label>Sector<select name="sector_id" required>${dashOptions(dashboardState.sectors)}</select></label><button>Crear instalación</button></form>${site?`<form class="card settings" data-dashboard-action="installation-edit"><h3>Editar instalación</h3><label>Nombre<input name="nombre" required maxlength="160" value="${dashEsc(site.nombre)}"></label><label>Sector<select name="sector_id" required>${dashOptions(dashboardState.sectors,'nombre',site.sector_id)}</select></label><button>Guardar instalación</button></form>`:''}<form class="card settings" data-dashboard-action="invite"><h3>Invitar miembro</h3><label>Correo<input name="email_destino" type="email" required></label><label>Rol<select name="rol"><option value="lector">Lector</option><option value="analista">Analista</option><option value="operador">Operador</option><option value="administrador">Administrador</option></select></label><button>Enviar invitación</button></form></div>`:''}
    ${dashboardState.org&&admin?`<section class="card"><h3>Miembros</h3>${dashTable(dashboardState.members,[['nombre','Nombre'],['rol','Rol'],['activo','Activo']],row=>`<button type="button" data-member-role="${dashEsc(row.usuario_id)}">Cambiar rol</button> <button type="button" data-member-active="${dashEsc(row.usuario_id)}" data-active="${!row.activo}">${row.activo?'Desactivar':'Activar'}</button>`)}</section><section class="card"><h3>Invitaciones</h3>${dashTable(dashboardState.invites,[['email_destino','Correo'],['rol','Rol'],['estado','Estado'],['expira_en','Vence UTC']],row=>row.estado==='pendiente'?`<button type="button" data-invite-revoke="${dashEsc(row.id)}">Revocar</button>`:'')}</section>`:''}
    ${site?`<section class="card"><h3>Inventario · ${dashEsc(site.nombre)}</h3><div class="inventory-grid"><div><h4>Reservorios</h4>${dashTable(dashboardState.reservoirs,[['nombre','Nombre'],['capacidad_l','Capacidad L'],['activo','Activo']],admin?row=>resourceActions('reservorios',row):null)}</div><div><h4>Dispositivos</h4>${dashTable(dashboardState.devices,[['uid','Serial'],['estado','Estado'],['ultima_comunicacion','Última comunicación']],admin?row=>`<button type="button" data-resource-delete="dispositivos" data-resource-id="${dashEsc(row.id)}">Revocar</button>`:null)}</div><div><h4>Puntos</h4>${dashTable(dashboardState.points,[['nombre','Nombre'],['funcion','Función'],['activo','Activo']],admin?row=>resourceActions('puntos',row):null)}</div><div><h4>Sensores</h4>${dashTable(dashboardState.sensors,[['canal','Canal'],['tipo','Tipo'],['activo','Activo'],['monitoreo_habilitado','Monitoreo habilitado']],admin?row=>`${resourceActions('sensores',row)} <button type="button" data-sensor-monitor="${dashEsc(row.id)}" data-enabled="${row.monitoreo_habilitado===true}">${row.monitoreo_habilitado===true?'Desactivar monitoreo':'Activar monitoreo'}</button>`:null)}</div></div></section><section class="card"><h3>Calibraciones</h3>${dashTable(dashboardState.calibrations,[['sensor','Canal'],['version','Versión'],['metodo','Método'],['patron_referencia','Patrón'],['responsable_usuario_id','Responsable (ID)'],['resultado','Resultado'],['proxima_calibracion','Próxima fecha'],['detalle','Parámetros']])}</section><section class="card"><h3>Configuración operativa</h3>${dashTable(dashboardState.configurations,[['version','Versión'],['vigente_desde','Desde UTC']])}</section>`:''}
    ${site&&admin?`<div class="configuration-grid"><form class="card settings" data-dashboard-action="reservoir"><h3>Crear reservorio</h3><label>Nombre<input name="nombre" required></label><label>Capacidad (L)<input name="capacidad_l" type="number" min="0.001" step="0.001" required></label><label>Altura útil (cm)<input name="altura_util_cm" type="number" min="0.001" step="0.001" required></label><button>Crear</button></form><form class="card settings" data-dashboard-action="link"><h3>Vincular dispositivo</h3><label>Serial<input name="uid" required></label><label>Código de activación<input name="codigo_activacion" type="password" required minlength="32"></label><button>Vincular</button></form><form class="card settings" data-dashboard-action="point"><h3>Crear punto</h3><label>Nombre<input name="nombre" required></label><label>Función<select name="funcion"><option value="suministro">Suministro</option><option value="consumo_directo">Consumo directo</option><option value="entrada_reservorio">Entrada de reservorio</option><option value="salida_reservorio">Salida de reservorio</option><option value="nivel">Nivel</option></select></label><label>Reservorio<select name="reservorio_id">${dashOptions(dashboardState.reservoirs)}</select></label><button>Crear</button></form><form class="card settings" data-dashboard-action="sensor"><h3>Crear sensor</h3><label>Dispositivo<select name="dispositivo_id" required>${dashOptions(dashboardState.devices,'uid')}</select></label><label>Punto<select name="punto_id" required>${dashOptions(dashboardState.points)}</select></label><label>Canal<input name="canal" required></label><label>Tipo<select name="tipo"><option value="caudal">Caudal</option><option value="nivel">Nivel</option><option value="presion">Presión</option><option value="ph">pH</option><option value="turbidez">Turbidez</option></select></label><button>Crear</button></form><form class="card settings" data-dashboard-action="calibration"><h3>Nueva calibración</h3><label>Sensor<select name="sensor_id" required>${dashOptions(dashboardState.sensors,'canal')}</select></label><label>Magnitud<select name="magnitud"><option value="caudal_lmin">Caudal L/min</option><option value="contador_l">Contador L</option><option value="nivel_cm">Nivel cm</option><option value="presion_kpa">Presión kPa</option><option value="ph">pH</option><option value="turbidez_ntu">Turbidez NTU</option></select></label><label>Vigente desde UTC<input name="vigente_desde" type="datetime-local" required></label><label>MÃ©todo<input name="metodo" maxlength="120" required></label><label>PatrÃ³n de referencia<input name="patron_referencia" maxlength="200" required></label><label>PrÃ³xima calibraciÃ³n<input name="proxima_calibracion" type="date" required></label><label>Factor<input name="factor" type="number" step="any" value="1" required></label><label>Offset<input name="offset" type="number" step="any" value="0" required></label><label>Mínimo<input name="minimo" type="number" step="any" value="0" required></label><label>Máximo<input name="maximo" type="number" step="any" value="100" required></label><label>Incertidumbre<input name="incertidumbre" type="number" min="0" step="any" value="0" required></label><button>Registrar calibración</button></form><form class="card settings" data-dashboard-action="configuration"><h3>Nueva configuración operativa</h3><label>Vigente desde UTC<input name="vigente_desde" type="datetime-local" required></label><label>Cadencia (s)<input name="cadencia_s" type="number" min="1" value="60" required></label><label>Desconexión (s)<input name="desconexion_s" type="number" min="10" value="180" required></label><label>Reglas JSON<textarea name="reglas_json" rows="5" required>${dashEsc(JSON.stringify(dashboardState.configurations.at(-1)?.parametros?.reglas||[]))}</textarea></label><label>Umbrales analíticos JSON<textarea name="analytics_json" rows="5" required>${dashEsc(JSON.stringify(dashboardState.configurations.at(-1)?.parametros?.analytics||{}))}</textarea></label><button>Crear versión</button></form></div>`:''}
  </section>`;
}
async function handleDashboardAction(action,data){
  if(action==='profile'){dashboardState.user=await dashboardApi('/perfil','PATCH',data);return;}
  if(action==='password'){await dashboardApi('/perfil/password','POST',data);location.assign('/#acceso');return;}
  if(action==='accept-invite'){await dashboardApi('/invitaciones/aceptar','POST',data);dashboardState.invitationToken='';history.replaceState(null,'','/dashboard/configuraciones');await loadDashboardContext();return;}
  if(action==='organization'){const created=await dashboardApi('/organizaciones','POST',data);await loadDashboardContext(created.id,'');return;}
  if(action==='installation'){const created=await dashboardApi(dashboardOrgPath()+'/instalaciones','POST',{...data,zona_horaria:'America/Lima'});await loadDashboardContext(dashboardState.org,created.id);return;}
  if(action==='installation-edit'){await dashboardApi(dashboardSitePath(),'PATCH',{...data,zona_horaria:'America/Lima'});await loadDashboardContext(dashboardState.org,dashboardState.installation);return;}
  if(action==='invite'){await dashboardApi(dashboardOrgPath()+'/invitaciones','POST',data);await loadDashboardConfiguration();return;}
  const base=dashboardSitePath();
  if(action==='reservoir')await dashboardApi(base+'/reservorios','POST',{...data,geometria:{schema_version:1,tipo:'seccion_constante'}});
  if(action==='link')await dashboardApi(base+'/vinculaciones','POST',data);
  if(action==='point')await dashboardApi(base+'/puntos','POST',{...data,reservorio_id:data.reservorio_id||null});
  if(action==='sensor')await dashboardApi(base+'/sensores','POST',{...data,modelo:null});
  if(action==='calibration'){
    const {sensor_id,magnitud,vigente_desde,factor,offset,minimo,maximo,incertidumbre,metodo,patron_referencia,proxima_calibracion}=data;
    await dashboardApi(base+'/sensores/'+encodeURIComponent(sensor_id)+'/calibraciones','POST',{vigente_desde:new Date(vigente_desde+'Z').toISOString(),vigente_hasta:null,parametros:{schema_version:1,magnitud,factor:Number(factor),offset:Number(offset),minimo:Number(minimo),maximo:Number(maximo),incertidumbre:Number(incertidumbre),trazabilidad:{metodo,patron_referencia,proxima_calibracion}}});
  }
  if(action==='configuration'){
    let reglas,analytics;try{reglas=JSON.parse(data.reglas_json);analytics=JSON.parse(data.analytics_json);}catch{throw new Error('Reglas y umbrales deben ser JSON válido.');}
    await dashboardApi(base+'/configuraciones','POST',{vigente_desde:new Date(data.vigente_desde+'Z').toISOString(),parametros:{schema_version:1,cadencia_s:Number(data.cadencia_s),desconexion_s:Number(data.desconexion_s),reglas,analytics}});
  }
  await loadDashboardConfiguration();
}
document.addEventListener('submit',async event=>{
  const action=event.target.dataset.dashboardAction;if(!action)return;event.preventDefault();
  const feedback=document.getElementById('dashboard-settings-feedback');if(feedback)feedback.textContent='Guardando…';
  try{await handleDashboardAction(action,Object.fromEntries(new FormData(event.target)));if(feedback)feedback.textContent='Cambios guardados.';route();}
  catch(error){if(feedback){feedback.textContent=error.message;feedback.dataset.error='true';}}
});
document.addEventListener('change',async event=>{
  if(event.target.id==='dashboard-org'){await loadDashboardContext(event.target.value,'');route();if(analyticsSession)loadAnalytics();}
  if(event.target.id==='dashboard-installation'){dashboardState.installation=event.target.value;syncAnalyticsSession();if(dashboardNeedsConfiguration())await loadDashboardConfiguration();route();if(analyticsSession)loadAnalytics();}
});
document.addEventListener('input',event=>{
  if(event.target.name!=='password_nueva'||!event.target.closest('[data-dashboard-action="password"]'))return;
  const value=event.target.value,meter=document.getElementById('dashboard-password-strength'),label=document.getElementById('dashboard-password-label');
  let score=0;if(value){score=1;if(value.length>=8){if(value.length>=12)score++;if(/[a-z]/.test(value)&&/[A-Z]/.test(value))score++;if(/\d/.test(value)&&/[^A-Za-z0-9]/.test(value))score++;}}
  if(meter)meter.value=score;if(label)label.textContent=!value?'Escribe al menos 8 caracteres.':value.length<8?'Muy corta':['','Básica','Aceptable','Buena','Fuerte'][score];
});
document.addEventListener('click',async event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.id==='dashboard-logout'){try{await dashboardApi('/auth/logout','POST');}finally{location.assign('/');}return;}
  const feedback=document.getElementById('dashboard-settings-feedback');
  try{
    if(button.dataset.memberRole){const rol=prompt('Nuevo rol: administrador, operador, analista o lector');if(!rol)return;if(!['administrador','operador','analista','lector'].includes(rol))throw new Error('Rol inválido.');await dashboardApi(dashboardOrgPath()+'/miembros/'+encodeURIComponent(button.dataset.memberRole),'PATCH',{rol});}
    else if(button.dataset.memberActive){if(!confirm('¿Confirmas el cambio de acceso de este miembro?'))return;await dashboardApi(dashboardOrgPath()+'/miembros/'+encodeURIComponent(button.dataset.memberActive),'PATCH',{activo:button.dataset.active==='true'});}
    else if(button.dataset.inviteRevoke){if(!confirm('¿Revocar esta invitación?'))return;await dashboardApi(dashboardOrgPath()+'/invitaciones/'+encodeURIComponent(button.dataset.inviteRevoke),'DELETE');}
    else if(button.dataset.resourceDelete){if(!confirm('¿Confirmas la baja? Se conservará el historial.'))return;await dashboardApi(dashboardSitePath()+'/'+button.dataset.resourceDelete+'/'+encodeURIComponent(button.dataset.resourceId),'DELETE');}
    else if(button.dataset.resourceEdit){
      const kind=button.dataset.resourceEdit,row=dashboardState[kind].find(item=>item.id===button.dataset.resourceId);if(!row)return;
      if(kind==='reservorios'){const nombre=prompt('Nombre',row.nombre);if(nombre===null)return;const capacidad_l=prompt('Capacidad (L)',row.capacidad_l);if(capacidad_l===null)return;const altura_util_cm=prompt('Altura útil (cm)',row.altura_util_cm);if(altura_util_cm===null)return;await dashboardApi(dashboardSitePath()+'/reservorios/'+encodeURIComponent(row.id),'PATCH',{nombre,capacidad_l,altura_util_cm,geometria:row.geometria||{schema_version:1,tipo:'seccion_constante'}});}
      if(kind==='puntos'){const nombre=prompt('Nombre',row.nombre);if(nombre===null)return;await dashboardApi(dashboardSitePath()+'/puntos/'+encodeURIComponent(row.id),'PATCH',{nombre,funcion:row.funcion,reservorio_id:row.reservorio_id||null});}
      if(kind==='sensores'){const canal=prompt('Canal',row.canal);if(canal===null)return;await dashboardApi(dashboardSitePath()+'/sensores/'+encodeURIComponent(row.id),'PATCH',{dispositivo_id:row.dispositivo_id,punto_id:row.punto_id,canal,tipo:row.tipo,modelo:row.modelo||null});}
    }else if(button.dataset.sensorMonitor){
      const enabled=button.dataset.enabled!=='true',english=document.documentElement.lang==='en';
      const warning=enabled?(english?'Enable monitoring? New readings may be used in analytics and alerts. Diagnostic readings captured while monitoring was off will remain excluded.':'¿Activar monitoreo? Las lecturas nuevas podrán usarse en analítica y alertas. Las lecturas diagnósticas capturadas mientras estuvo apagado seguirán excluidas.'):(english?'Disable monitoring? New readings will be stored for diagnostics but excluded from analytics, alerts, and control decisions.':'¿Desactivar monitoreo? Las nuevas lecturas se guardarán para diagnóstico, pero quedarán excluidas de analítica, alertas y decisiones de control.');
      if(!confirm(warning))return;
      const reason=prompt(english?'Reason (at least 8 characters)':'Motivo (mínimo 8 caracteres)');
      if(reason===null||reason.trim().length<8){if(feedback)feedback.textContent=english?'Enter a reason of at least 8 characters.':'Ingresa un motivo de al menos 8 caracteres.';return;}
      await dashboardApi(dashboardSitePath()+'/sensores/'+encodeURIComponent(button.dataset.sensorMonitor)+'/monitoreo','PATCH',{habilitado:enabled,motivo:reason.trim(),confirmado:true});
    }else return;
    await loadDashboardConfiguration();route();if(feedback)feedback.textContent='Cambio aplicado.';
  }catch(error){if(feedback){feedback.textContent=error.message;feedback.dataset.error='true';}}
});
async function bootstrapDashboard(){
  dashboardState.invitationToken=new URLSearchParams((location.search.slice(1)||'')+'&'+(location.hash.slice(1)||'')).get('token')||'';
  try{await restoreDashboardSession();await loadDashboardContext();dashboardState.loading=false;if(dashboardState.invitationToken&&location.pathname==='/web/invitacion')history.replaceState(null,'','/dashboard/configuraciones#token='+encodeURIComponent(dashboardState.invitationToken));route();if(analyticsSession)await loadAnalytics();}
  catch(error){dashboardState.error=error.message;const origin=new URLSearchParams(location.search).get('origen')==='simulado'?'?origen=simulado':'';location.replace(dashboardState.invitationToken?'/#invitacion='+encodeURIComponent(dashboardState.invitationToken):'/'+origin+'#acceso');}
}
