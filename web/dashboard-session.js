'use strict';

const dashboardState={token:null,user:null,orgs:[],org:'',installations:[],installation:'',role:'',sectors:[],members:[],reservoirs:[],devices:[],sensors:[],points:[],loading:true,error:''};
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
async function dashboardList(path){return (await dashboardApi(path+(path.includes('?')?'&':'?')+'limite=100')).datos;}
function dashboardOrgPath(){return '/organizaciones/'+encodeURIComponent(dashboardState.org);}
function dashboardSitePath(){return dashboardOrgPath()+'/instalaciones/'+encodeURIComponent(dashboardState.installation);}
function syncAnalyticsSession(){
  analyticsSession=dashboardState.installation?{api:'',installation:dashboardState.installation,origin:'real',days:'14',horizon:'24',variable:'',token:dashboardState.token}:null;
  analyticsResult=null;analyticsAlerts=[];analyticsError='';analyticsUpdated=null;alertPage=0;
}
async function loadDashboardContext(preferredOrg='',preferredInstallation=''){
  dashboardState.orgs=await dashboardList('/organizaciones');
  dashboardState.org=dashboardState.orgs.some(o=>o.id===preferredOrg)?preferredOrg:(dashboardState.orgs[0]?.id||'');
  dashboardState.role=dashboardState.orgs.find(o=>o.id===dashboardState.org)?.mi_rol||'';
  dashboardState.installations=dashboardState.org?await dashboardList(dashboardOrgPath()+'/instalaciones'):[];
  dashboardState.installation=dashboardState.installations.some(i=>i.id===preferredInstallation&&i.activo)?preferredInstallation:(dashboardState.installations.find(i=>i.activo)?.id||'');
  syncAnalyticsSession();
  await loadDashboardConfiguration();
}
async function loadDashboardConfiguration(){
  if(dashboardState.org&&dashboardState.role==='administrador'&&!dashboardState.sectors.length)dashboardState.sectors=await dashboardList('/catalogos/sectores');
  dashboardState.members=dashboardState.org&&dashboardState.role==='administrador'?await dashboardList(dashboardOrgPath()+'/miembros'):[];
  if(!dashboardState.installation){dashboardState.reservoirs=[];dashboardState.devices=[];dashboardState.sensors=[];dashboardState.points=[];return;}
  const base=dashboardSitePath();
  [dashboardState.reservoirs,dashboardState.devices,dashboardState.sensors,dashboardState.points]=await Promise.all(['reservorios','dispositivos','sensores','puntos'].map(kind=>dashboardList(base+'/'+kind)));
}
function dashOptions(rows,label='nombre'){return '<option value="">Seleccionar</option>'+rows.map(row=>`<option value="${dashEsc(row.id)}">${dashEsc(row[label]||row.uid||row.id)}</option>`).join('');}
function dashTable(rows,columns){return rows.length?`<div class="table-wrap"><table><thead><tr>${columns.map(([,label])=>`<th>${dashEsc(label)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${columns.map(([key])=>`<td>${dashEsc(row[key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:'<p class="analytics-empty">Todavía no hay registros.</p>';}
function dashboardEmptyState(){
  const missingOrg=!dashboardState.org;
  return `<section class="card dashboard-onboarding"><span class="eyebrow">PRIMEROS PASOS</span><h2>${missingOrg?'Configura tu sistema hírico':'Crea tu primera instalación'}</h2><p>${missingOrg?'Aún no tienes una organización. Configúrala para empezar a trabajar con datos reales.':'Tu organización está lista, pero todavía no tiene una instalación activa.'}</p><a class="primary-button" href="/dashboard/configuraciones">Configurar sistema</a></section>`;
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
    </div>
    ${dashboardState.orgs.length?`<section class="card"><h3>Contexto activo</h3><div class="analytics-controls"><label>Organización<select id="dashboard-org">${dashOptions(dashboardState.orgs)}</select></label><label>Instalación<select id="dashboard-installation">${dashOptions(dashboardState.installations)}</select></label></div><p>${org?dashEsc(org.nombre)+' · Rol '+dashEsc(dashboardState.role):'Selecciona una organización.'}</p></section>`:'<section class="card dashboard-callout"><h3>Aún no tienes organización</h3><p>Usa el formulario anterior para crearla; quedarás como administrador.</p></section>'}
    ${dashboardState.org&&admin?`<form class="card settings" data-dashboard-action="installation"><h3>Nueva instalación</h3><label>Nombre<input name="nombre" required maxlength="160"></label><label>Sector<select name="sector_id" required>${dashOptions(dashboardState.sectors)}</select></label><button>Crear instalación</button></form>`:''}
    ${dashboardState.org?`<section class="card"><h3>Miembros</h3>${dashTable(dashboardState.members,[['nombre','Nombre'],['rol','Rol'],['activo','Activo']])}</section>`:''}
    ${site?`<section class="card"><h3>Inventario · ${dashEsc(site.nombre)}</h3><div class="inventory-grid"><div><h4>Reservorios</h4>${dashTable(dashboardState.reservoirs,[['nombre','Nombre'],['capacidad_l','Capacidad L'],['activo','Activo']])}</div><div><h4>Dispositivos</h4>${dashTable(dashboardState.devices,[['uid','Serial'],['estado','Estado'],['ultima_comunicacion','Última comunicación']])}</div><div><h4>Puntos</h4>${dashTable(dashboardState.points,[['nombre','Nombre'],['funcion','Función'],['activo','Activo']])}</div><div><h4>Sensores</h4>${dashTable(dashboardState.sensors,[['canal','Canal'],['tipo','Tipo'],['activo','Activo']])}</div></div></section>`:''}
    ${site&&admin?`<div class="configuration-grid"><form class="card settings" data-dashboard-action="reservoir"><h3>Crear reservorio</h3><label>Nombre<input name="nombre" required></label><label>Capacidad (L)<input name="capacidad_l" type="number" min="0.001" step="0.001" required></label><label>Altura útil (cm)<input name="altura_util_cm" type="number" min="0.001" step="0.001" required></label><button>Crear</button></form><form class="card settings" data-dashboard-action="link"><h3>Vincular dispositivo</h3><label>Serial<input name="uid" required></label><label>Código de activación<input name="codigo_activacion" type="password" required minlength="32"></label><button>Vincular</button></form><form class="card settings" data-dashboard-action="point"><h3>Crear punto</h3><label>Nombre<input name="nombre" required></label><label>Función<select name="funcion"><option value="suministro">Suministro</option><option value="consumo_directo">Consumo directo</option><option value="entrada_reservorio">Entrada de reservorio</option><option value="salida_reservorio">Salida de reservorio</option><option value="nivel">Nivel</option></select></label><label>Reservorio<select name="reservorio_id">${dashOptions(dashboardState.reservoirs)}</select></label><button>Crear</button></form><form class="card settings" data-dashboard-action="sensor"><h3>Crear sensor</h3><label>Dispositivo<select name="dispositivo_id" required>${dashOptions(dashboardState.devices,'uid')}</select></label><label>Punto<select name="punto_id" required>${dashOptions(dashboardState.points)}</select></label><label>Canal<input name="canal" required></label><label>Tipo<select name="tipo"><option value="caudal">Caudal</option><option value="nivel">Nivel</option><option value="presion">Presión</option><option value="ph">pH</option><option value="turbidez">Turbidez</option></select></label><button>Crear</button></form></div>`:''}
  </section>`;
}
async function handleDashboardAction(action,data){
  if(action==='profile'){dashboardState.user=await dashboardApi('/perfil','PATCH',data);return;}
  if(action==='password'){await dashboardApi('/perfil/password','POST',data);location.assign('/#acceso');return;}
  if(action==='organization'){const created=await dashboardApi('/organizaciones','POST',data);await loadDashboardContext(created.id,'');return;}
  if(action==='installation'){const created=await dashboardApi(dashboardOrgPath()+'/instalaciones','POST',{...data,zona_horaria:'America/Lima'});await loadDashboardContext(dashboardState.org,created.id);return;}
  const base=dashboardSitePath();
  if(action==='reservoir')await dashboardApi(base+'/reservorios','POST',{...data,geometria:{schema_version:1,tipo:'seccion_constante'}});
  if(action==='link')await dashboardApi(base+'/vinculaciones','POST',data);
  if(action==='point')await dashboardApi(base+'/puntos','POST',{...data,reservorio_id:data.reservorio_id||null});
  if(action==='sensor')await dashboardApi(base+'/sensores','POST',{...data,modelo:null});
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
  if(event.target.id==='dashboard-installation'){dashboardState.installation=event.target.value;syncAnalyticsSession();await loadDashboardConfiguration();route();if(analyticsSession)loadAnalytics();}
});
document.addEventListener('input',event=>{
  if(event.target.name!=='password_nueva'||!event.target.closest('[data-dashboard-action="password"]'))return;
  const value=event.target.value,meter=document.getElementById('dashboard-password-strength'),label=document.getElementById('dashboard-password-label');
  let score=0;if(value){score=1;if(value.length>=8){if(value.length>=12)score++;if(/[a-z]/.test(value)&&/[A-Z]/.test(value))score++;if(/\d/.test(value)&&/[^A-Za-z0-9]/.test(value))score++;}}
  if(meter)meter.value=score;if(label)label.textContent=!value?'Escribe al menos 8 caracteres.':value.length<8?'Muy corta':['','Básica','Aceptable','Buena','Fuerte'][score];
});
document.addEventListener('click',async event=>{
  if(event.target.closest('#dashboard-logout')){try{await dashboardApi('/auth/logout','POST');}finally{location.assign('/');}}
});
async function bootstrapDashboard(){
  try{await restoreDashboardSession();await loadDashboardContext();dashboardState.loading=false;route();if(analyticsSession)await loadAnalytics();}
  catch(error){dashboardState.error=error.message;location.replace('/#acceso');}
}
