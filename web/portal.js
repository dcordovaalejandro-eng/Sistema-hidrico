'use strict';
// Same-origin API. Access token in memory; refresh only in HttpOnly cookie.
const portal = {token:null,user:null,orgs:[],org:'',installation:'',role:'',tab:'overview',generation:0,refresh:null,report:[],busy:false};
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function notice(message,error=false){$('notice').textContent=message;$('notice').className=error?'error':'';}
function clearSession(){Object.assign(portal,{token:null,user:null,orgs:[],org:'',installation:'',role:'',tab:'overview',report:[],resources:{},query:null,edit:null});portal.generation++;$('workspace').hidden=true;$('account').hidden=false;$('logout').hidden=true;$('content').innerHTML='';$('identity').textContent='Accede a tus organizaciones e instalaciones.';}
async function api(path,method='GET',body,retry=true){
  const session=portal.token;
  const csrf=document.cookie.split('; ').find(c=>c.startsWith('csrf_token='))?.slice(11);
  const response=await fetch('/api/v1'+path,{method,credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(30000),
    headers:{...(session?{Authorization:'Bearer '+session}:{}),...(body?{'Content-Type':'application/json'}:{}),...(path==='/auth/web/refresh'&&csrf?{'X-CSRF-Token':decodeURIComponent(csrf)}:{})},body:body?JSON.stringify(body):undefined});
  if(response.status===401 && session && retry && !path.startsWith('/auth/')){
    if(!portal.refresh)portal.refresh=api('/auth/web/refresh','POST',undefined,false).then(data=>{if(portal.token===session)portal.token=data.access_token;}).finally(()=>portal.refresh=null);
    try{await portal.refresh;}catch(error){if(portal.token===session)clearSession();throw error;}
    if(!portal.token)throw new Error('Sesión cerrada.');
    return api(path,method,body,false);
  }
  if(!response.ok){if(response.status===401&&portal.token===session&&session)clearSession();const error=await response.json().catch(()=>({}));throw new Error((({401:'Sesión inválida. Vuelve a entrar.',403:'Tu rol no permite esta acción.',404:'Recurso no disponible.',409:'El recurso cambió o tiene dependencias activas.',422:'Revisa los campos y el rango de fechas.',429:'Demasiados intentos. Espera antes de reintentar.',503:'Servicio no disponible.'})[response.status]||'No se completó la operación. '+response.status)+(error.codigo?' ('+error.codigo+')':''));}
  return response.status===204?null:response.json();
}
async function listing(path){let rows=[],cursor=null;do{const page=await api(path+(path.includes('?')?'&':'?')+new URLSearchParams({limite:100,...(cursor?{cursor}:{})}));rows.push(...page.datos);cursor=page.siguiente_cursor;if(rows.length>10000)throw new Error('Listado demasiado grande para esta vista.');}while(cursor);return rows;}
function options(rows,key='id',label='nombre'){return '<option value="">Seleccionar</option>'+rows.map(r=>`<option value="${esc(r[key])}">${esc(r[label]||r.uid||r[key])}</option>`).join('');}
function orgPath(){return '/organizaciones/'+encodeURIComponent(portal.org);}
function sitePath(){return orgPath()+'/instalaciones/'+encodeURIComponent(portal.installation);}
function admin(){return portal.role==='administrador';}
function operator(){return ['administrador','operador'].includes(portal.role);}
function field(name,label,type='text',value=''){return `<label>${esc(label)}<input name="${esc(name)}" type="${type}" value="${esc(value)}" required ${type==='number'?'step="0.001" min="0.001"':''} ${type==='password'?'autocomplete="off"':''}></label>`;}
function passwordStrength(value){
  if(!value)return {score:0,label:'Escribe al menos 8 caracteres.'};
  if(value.length<8)return {score:1,label:'Muy corta'};
  let score=1;
  if(value.length>=12)score++;
  if(/[a-z]/.test(value)&&/[A-Z]/.test(value))score++;
  if(/\d/.test(value)&&/[^A-Za-z0-9]/.test(value))score++;
  return {score,label:['','Básica','Aceptable','Buena','Fuerte'][score]};
}
function enhancePasswordFields(root=document){
  root.querySelectorAll('input[autocomplete="new-password"],input[name="password_nueva"]').forEach((input,index)=>{
    input.minLength=8;
    let indicator=input.parentElement.querySelector('.password-strength');
    if(!indicator){
      indicator=document.createElement('span');
      indicator.className='password-strength';
      indicator.id=input.id?input.id+'-strength':'password-strength-'+input.name+'-'+index;
      indicator.innerHTML='<span class="password-strength-track" aria-hidden="true"><span class="password-strength-bar"></span></span><span class="password-strength-label"></span>';
      input.insertAdjacentElement('afterend',indicator);
      input.setAttribute('aria-describedby',indicator.id);
    }
    const update=()=>{const result=passwordStrength(input.value);indicator.dataset.score=String(result.score);indicator.querySelector('.password-strength-label').textContent=result.label;};
    if(!input.dataset.strengthReady){input.addEventListener('input',update);input.dataset.strengthReady='true';}
    update();
  });
}
function select(name,label,values){return `<label>${esc(label)}<select name="${name}" required>${values.map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join('')}</select></label>`;}
function form(action,title,fields){return `<form data-action="${action}"><h2>${title}</h2>${fields}<button>Guardar</button></form>`;}
function table(rows,columns,actions){if(!rows.length)return '<p>Sin registros disponibles.</p>';return `<div class="table-wrap"><table><thead><tr>${columns.map(([k,label])=>`<th scope="col">${esc(label)}</th>`).join('')}${actions?'<th>Acciones</th>':''}</tr></thead><tbody>${rows.map((r,i)=>`<tr>${columns.map(([k])=>`<td>${esc(r[k])}</td>`).join('')}${actions?'<td>'+actions(r,i)+'</td>':''}</tr>`).join('')}</tbody></table></div>`;}
async function organizations(preferredOrg='',preferredInstallation=''){const generation=++portal.generation;const rows=await listing('/organizaciones');if(generation!==portal.generation)return;portal.orgs=rows;$('org').innerHTML=options(rows);portal.org=rows.some(r=>r.id===preferredOrg)?preferredOrg:'';portal.installation='';portal.role=rows.find(r=>r.id===portal.org)?.mi_rol||'';$('org').value=portal.org;$('installation').innerHTML=options([]);if(portal.org){const sites=await listing(orgPath()+'/instalaciones');if(generation!==portal.generation)return;$('installation').innerHTML=options(sites.filter(r=>r.activo));portal.installation=sites.some(r=>r.id===preferredInstallation&&r.activo)?preferredInstallation:'';$('installation').value=portal.installation;}await render();}
function utcValue(value){const date=new Date(value+'Z');if(!value||!Number.isFinite(date.getTime()))throw new Error('Indica una fecha UTC válida.');return date.toISOString();}
function numeric(name,label,value,step='any'){return `<label>${esc(label)}<input name="${esc(name)}" type="number" step="${step}" value="${esc(value)}" required></label>`;}
async function render(){
  portal.edit=null;
  const generation=++portal.generation;portal.report=[];const content=$('content');content.innerHTML='<p>Cargando…</p>';
  document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tab===portal.tab)));
  $('role').textContent=portal.role?'Rol: '+portal.role:'';
  try{let html='';
    if(portal.tab==='profile')html=form('profile','Mi perfil',field('nombre','Nombre','text',portal.user.nombre))+form('password','Cambiar contraseña',field('password_actual','Contraseña actual','password')+field('password_nueva','Nueva contraseña (mínimo 8 caracteres)','password'))+form('accept','Aceptar invitación',field('token','Código de invitación','password'));
    else if(portal.tab==='admin'){
      html=form('org','Crear organización',field('nombre','Nombre')+select('tipo','Tipo',['hogar','empresa','institucion']));
      if(portal.org&&admin()){
        const sectors=await listing('/catalogos/sectores');
        const members=await listing(orgPath()+'/miembros');
        html+=form('installation','Crear instalación',field('nombre','Nombre')+`<label>Sector<select name="sector_id" required>${options(sectors)}</select></label>`);
        if(portal.installation)html+=form('installation-edit','Editar instalación seleccionada',field('nombre','Nuevo nombre')+`<label>Sector<select name="sector_id" required>${options(sectors)}</select></label>`);
        html+='<h2>Miembros</h2>'+table(members,[['nombre','Nombre'],['rol','Rol'],['activo','Activo']],r=>`<button data-member="${esc(r.usuario_id)}">Cambiar rol</button><button data-member-active="${esc(r.usuario_id)}" data-active="${!r.activo}">${r.activo?'Desactivar':'Activar'}</button>`);
        const invites=await listing(orgPath()+'/invitaciones');
        html+='<h2>Invitaciones</h2>'+table(invites,[['email_destino','Correo'],['rol','Rol'],['estado','Estado'],['expira_en','Vence UTC']],r=>r.estado==='pendiente'?`<button data-revoke-invite="${esc(r.id)}">Revocar</button>`:'');
        html+=form('invite','Invitar por correo',field('email_destino','Correo','email')+select('rol','Rol',['lector','analista','operador','administrador']));
      }
    }else if(!portal.installation){html='<article><h2>Prepara tu instalación</h2><p>Crea tu organización e instalación en la pestaña Organización, o acepta una invitación en Mi cuenta. Después podrás vincular un equipo con su serial y código de activación.</p><p>No necesitas tener el prototipo hoy: puedes vincularlo más adelante.</p></article>';}
    else if(portal.tab==='inventory'){
      const base=sitePath();const [reservoirs,devices,sensors,points]=await Promise.all(['reservorios','dispositivos','sensores','puntos'].map(k=>listing(base+'/'+k)));
      if(generation===portal.generation)portal.resources={reservorios:reservoirs,puntos:points,sensores:sensors};
      for(const [kind,title,rows,cols] of [['reservorios','Reservorios',reservoirs,[['nombre','Nombre'],['capacidad_l','Capacidad L'],['altura_util_cm','Altura cm'],['activo','Activo']]],['dispositivos','Dispositivos',devices,[['uid','Serial'],['modelo_nombre','Modelo físico'],['revision_hardware','Revisión'],['origen','Origen'],['estado','Estado registrado'],['ultima_comunicacion','Última comunicación UTC']]],['puntos','Puntos',points,[['id','ID'],['nombre','Nombre'],['funcion','Función'],['activo','Activo']]],['sensores','Sensores',sensors,[['id','ID'],['canal','Canal'],['tipo','Tipo'],['activo','Activo']]]]){
        html+='<article><h2>'+title+'</h2>'+table(rows,cols,admin()?r=>`${kind!=='dispositivos'&&r.activo?`<button data-edit-kind="${kind}" data-edit-id="${esc(r.id)}">Editar</button>`:''}<button data-deactivate="${kind}/${esc(r.id)}">${kind==='dispositivos'?'Revocar':'Desactivar'}</button>`:null)+'</article>';
      }
      html+='<p>El estado del equipo es el registrado en servidor. La fecha de comunicación permite evaluar su antigüedad; no implica conexión en vivo.</p>';
      if(admin())html+='<p>Puedes vincular el prototipo ahora o más adelante. El modelo se obtiene del inventario técnico después de validar la serial y el código; no tienes que elegirlo.</p><div class="grid">'+form('reservoir','Crear reservorio',field('nombre','Nombre')+field('capacidad_l','Capacidad (L)','number')+field('altura_util_cm','Altura útil (cm)','number'))+form('link','Vincular dispositivo',field('uid','Serial')+field('codigo_activacion','Código de activación','password'))+form('point','Crear punto',field('nombre','Nombre')+select('funcion','Función',['suministro','consumo_directo','entrada_reservorio','salida_reservorio','nivel'])+`<label>Reservorio (si corresponde)<select name="reservorio_id">${options(reservoirs.filter(r=>r.activo))}</select></label>`)+form('sensor','Crear sensor',`<label>Dispositivo<select name="dispositivo_id" required>${options(devices.filter(d=>d.estado!=='revocado'),'id','uid')}</select></label><label>Punto<select name="punto_id" required>${options(points.filter(p=>p.activo))}</select></label>`+field('canal','Canal')+select('tipo','Tipo',['caudal','nivel','presion','ph','turbidez']))+'</div>';
      const [calibrationPages,configurations]=await Promise.all([Promise.all(sensors.map(s=>listing(base+'/sensores/'+encodeURIComponent(s.id)+'/calibraciones'))),listing(base+'/configuraciones')]);
      const calibrationRows=calibrationPages.flatMap((rows,i)=>rows.map(r=>({...r,sensor:sensors[i].canal,detalle:JSON.stringify(r.parametros)})));
      html+='<article><h2>Calibraciones</h2>'+table(calibrationRows,[['sensor','Canal'],['version','Versión'],['vigente_desde','Desde UTC'],['vigente_hasta','Hasta UTC'],['detalle','Parámetros']])+'</article>';
      html+='<article><h2>Configuraciones operativas</h2>'+table(configurations.map(r=>({...r,cadencia:r.parametros?.cadencia_s,desconexion:r.parametros?.desconexion_s})),[['version','Versión'],['vigente_desde','Desde UTC'],['cadencia','Cadencia (s)'],['desconexion','Desconexión (s)']])+'</article>';
      if(admin()){const last=configurations.at(-1)?.parametros||{};html+='<div class="grid">'+form('calibration','Registrar calibración',`<label>Sensor<select name="sensor_id" required>${options(sensors.filter(s=>s.activo),'id','canal')}</select></label>`+select('magnitud','Magnitud',['caudal_lmin','contador_l','nivel_cm','presion_kpa','ph','turbidez_ntu'])+field('vigente_desde','Vigente desde (UTC)','datetime-local')+numeric('factor','Factor',1)+numeric('offset','Offset',0)+numeric('minimo','Mínimo',0)+numeric('maximo','Máximo',100)+numeric('incertidumbre','Incertidumbre',0))+form('configuration','Nueva configuración',field('vigente_desde','Vigente desde (UTC)','datetime-local')+numeric('cadencia_s','Cadencia (s)',last.cadencia_s??60,1)+numeric('desconexion_s','Desconexión (s)',last.desconexion_s??180,1)+`<label>Reglas (JSON)<textarea name="reglas_json" rows="5" required>${esc(JSON.stringify(last.reglas??[]))}</textarea></label><label>Umbrales analíticos (JSON)<textarea name="analytics_json" rows="5" required>${esc(JSON.stringify(last.analytics??{}))}</textarea></label>`)+'</div><p>Cada guardado crea una versión nueva; se precargan las reglas y umbrales de la última configuración.</p>';}
    }else{
      const end=new Date(),start=new Date(end-14*86400000);
      html=`<form data-action="analytics"><h2>Consumo, nivel y tendencias</h2><p>Datos reales de la instalación. Si aún no hay mediciones, verás un estado vacío.</p><div class="grid">${field('desde','Desde (UTC)','datetime-local',start.toISOString().slice(0,16))}${field('hasta','Hasta (UTC)','datetime-local',end.toISOString().slice(0,16))}${select('horizonte','Horizonte (horas)',['6','12','24'])}</div><button>Consultar</button></form><div id="analysis"></div><div id="incidents"></div>`;
    }
    if(generation===portal.generation){content.innerHTML=html;enhancePasswordFields(content);}
  }catch(error){if(generation===portal.generation){content.innerHTML='<p>No se pudo cargar la sección.</p>';notice(error.message,true);}}
}
function chart(rows){const clean=rows.filter(r=>Number.isFinite(r.valor));if(!clean.length)return '<p>Sin historia para graficar.</p>';const max=Math.max(...clean.map(r=>r.valor),1);let segments=[],current=[];rows.forEach((r,i)=>{if(Number.isFinite(r.valor))current.push(`${10+i*580/Math.max(1,rows.length-1)},${160-r.valor/max*140}`);else{segments.push(current);current=[];}});segments.push(current);return `<svg viewBox="0 0 600 180" role="img" aria-label="Histórico, huecos sin interpolación"><text x="5" y="15">${max.toFixed(2)}</text><text x="5" y="178">0</text>${segments.filter(s=>s.length).map(s=>`<polyline fill="none" stroke="#0b3d91" stroke-width="2" points="${s.join(' ')}"/>`).join('')}</svg>`;}
function csv(rows){const keys=[...new Set(rows.flatMap(r=>Object.keys(r)))];const cell=v=>'"'+String(v??'').replace(/^[=+@\-\t\r]/,"'$&").replaceAll('"','""')+'"';return [keys,...rows.map(r=>keys.map(k=>r[k]))].map(r=>r.map(cell).join(',')).join('\r\n');}
async function submit(action,data){
  const base=portal.installation?sitePath():null;
  const edit=portal.edit?.action===action?portal.edit:null;
  const method=edit?'PATCH':'POST';const suffix=edit?'/'+encodeURIComponent(edit.id):'';
  if(action==='login'){const result=await api('/auth/web/login','POST',data);portal.token=result.access_token;portal.user=result.usuario;$('account').hidden=true;$('workspace').hidden=false;$('logout').hidden=false;$('identity').textContent=result.usuario.nombre;if(challengeToken&&location.pathname.endsWith('/invitacion'))portal.tab='profile';await organizations();if(challengeToken&&portal.tab==='profile')document.querySelector('[data-action=accept] input[name=token]').value=challengeToken;notice('Sesión iniciada.');return;}
  if(action==='register'){await api('/auth/registro','POST',data);notice('Cuenta creada. Verifica tu correo e inicia sesión. Podrás vincular el prototipo más adelante.');return;}
  if(action==='mail'){
    const endpoint = data.purpose === 'recuperar' ? '/auth/solicitar-recuperacion' : '/auth/solicitar-verificacion';
    await api(endpoint,'POST',{email:data.email});
    notice(data.purpose === 'recuperar' ? 'Si el correo está registrado, te enviamos un enlace para restablecer tu contraseña.' : 'Si el correo está registrado, te enviamos un enlace para verificarlo.');
    return;
  }
  if(action==='challenge'){
    const purpose = data.purpose === 'verificar-email' ? 'verificar-email' : 'recuperar';
    if(purpose==='recuperar' && !data.password_nueva) throw new Error('Indica la nueva contraseña para restablecer el acceso.');
    const payload={token:data.token};
    if(purpose==='recuperar')payload.password_nueva=data.password_nueva;
    await api('/auth/'+purpose,'POST',payload);
    notice(purpose==='recuperar' ? 'Contraseña actualizada. Ya puedes iniciar sesión.' : 'Correo verificado. Ya puedes entrar a tu cuenta.');
    return;
  }
  if(action==='analytics'){
    data.origen='real';
    const generation=++portal.generation;
    $('latest-readings')?.remove();
    $('analysis').innerHTML='<p>Cargando consulta…</p>';portal.report=[];
    const q=new URLSearchParams({instalacion_id:portal.installation,origen:data.origen,horizonte:data.horizonte,desde:new Date(data.desde+'Z').toISOString(),hasta:new Date(data.hasta+'Z').toISOString()});
    const [patterns,predictions,alerts,incidents,notifications,latest]=await Promise.all([...['patterns','predictions','alerts','incidents','notifications'].map(k=>api('/analytics/'+k+'?'+q)),api(base+'/resumen?origen='+encodeURIComponent(data.origen))]);
    if(generation!==portal.generation)return;
    portal.query=q.toString();
    portal.report=patterns.datos.map(r=>({instalacion_id:portal.installation,origen:data.origen,desde_utc:q.get('desde'),hasta_utc:q.get('hasta'),punto_id:r.punto_id,consumo_real_l:r.consumo_real,consumo_esperado_l:r.consumo_esperado,media_diaria_l:r.promedio_diario_l}));
    const target=$('analysis');if(!target)return;
    const units={nivel_cm:'cm',caudal_lmin:'L/min',presion_kpa:'kPa',ph:'pH',turbidez_ntu:'NTU'};
    const readings=latest.datos.map(r=>({...r,lectura:r.calidad==='valida'&&r.valor!==null?`${r.valor} ${units[r.magnitud]||''}`:'Sin lectura válida',antiguedad:r.capturado_en?new Date(r.capturado_en)<new Date(Date.now()-3600000)?'Más de una hora':'Menos de una hora':'Sin fecha'}));
    target.insertAdjacentHTML('beforebegin','<article id="latest-readings"><h2>Últimas mediciones · '+esc(data.origen)+'</h2><p>Última lectura registrada por sensor; independiente del rango histórico. La antigüedad no sustituye el umbral de desconexión del equipo.</p>'+table(readings,[['punto','Punto'],['tipo','Sensor'],['lectura','Lectura'],['capturado_en','Captura UTC'],['antiguedad','Antigüedad'],['estado','Estado registrado']])+(latest.hay_mas?'<p>Se muestran los primeros 100 sensores.</p>':'')+'</article>');
    target.innerHTML=`<p class="badge">${esc(data.origen)} · Consulta ${esc(new Date().toISOString())}</p><h2>Consumo</h2>`+table(patterns.datos,[['punto_id','Punto'],['consumo_real','Última hora completa (L)'],['consumo_esperado','Esperado (L)'],['promedio_diario_l','Media diaria (L)']])+`<button id="export-report" ${portal.report.length?'':'disabled'}>Exportar consumo consultado (CSV)</button><h2>Histórico y pronóstico</h2>`+predictions.datos.map(r=>`<article><h3>${esc(r.variable)} · Punto ${esc(r.punto_id)}</h3><p>Estimado +${esc(r.horizonte)} h: ${esc(r.estimado)} · Intervalo ${esc(r.limite_inferior)} – ${esc(r.limite_superior)}</p>${chart(r.historial)}<p>Inicio ${esc(r.historial[0]?.fecha)} · Fin ${esc(r.historial.at(-1)?.fecha)}</p></article>`).join('')+(predictions.datos.length?'':'<p>Historial insuficiente para pronosticar.</p>')+'<h2>Alertas (primeras 100)</h2>'+table(alerts.datos,[['mensaje','Mensaje'],['severidad','Severidad'],['estado','Estado'],['fecha_estimada','Fecha estimada UTC']],operator()?r=>`<button data-alert-state="resuelta" data-alert-id="${esc(r.id)}">Resolver</button><button data-alert-state="ignorada" data-alert-id="${esc(r.id)}">Ignorar</button>`:null);
    $('incidents').innerHTML='<h2>Incidentes operativos</h2><p>Notificaciones activas para ti: '+esc(notifications.datos.length)+(notifications.datos.length===100?' (se muestran las primeras 100)':'')+'</p>'+table(incidents.datos,[['mensaje','Mensaje'],['nivel','Prioridad'],['estado','Estado'],['creada_en','Creada UTC']],operator()?r=>r.estado==='abierta'?`<button data-incident-id="${esc(r.id)}" data-incident-state="reconocida">Reconocer</button><button data-incident-id="${esc(r.id)}" data-incident-state="resuelta">Resolver</button><button data-incident-id="${esc(r.id)}" data-incident-state="descartada">Descartar</button>`:r.estado==='reconocida'?`<button data-incident-id="${esc(r.id)}" data-incident-state="resuelta">Resolver</button><button data-incident-id="${esc(r.id)}" data-incident-state="descartada">Descartar</button>`:'':null)+(incidents.datos.length===100?'<p>Se muestran los primeros 100 incidentes. Reduce el rango de fechas para consultar otros.</p>':'');return;
  }
  if(action==='org'){const created=await api('/organizaciones','POST',data);await organizations(created.id);return;}
  if(action==='profile'){portal.user=await api('/perfil','PATCH',data);$('identity').textContent=portal.user.nombre;}
  else if(action==='password'){await api('/perfil/password','POST',data);clearSession();notice('Contraseña actualizada. Inicia sesión nuevamente.');return;}
  else if(action==='accept'){await api('/invitaciones/aceptar','POST',data);await organizations();return;}
  else{
    if(!admin())throw new Error('Se requiere rol administrador.');
    if(action==='installation'){const created=await api(orgPath()+'/instalaciones','POST',{...data,zona_horaria:'America/Lima'});await organizations(portal.org,created.id);notice('Instalación creada. Puedes vincular el prototipo ahora o después.');return;}
    else if(action==='installation-edit')await api(base,'PATCH',{...data,zona_horaria:'America/Lima'});
    else if(action==='invite')await api(orgPath()+'/invitaciones','POST',data);
    else if(action==='reservoir')await api(base+'/reservorios'+suffix,method,{...data,geometria:{schema_version:1,tipo:'seccion_constante'}});
    else if(action==='point')await api(base+'/puntos'+suffix,method,{...data,reservorio_id:data.reservorio_id||null});
    else if(action==='sensor')await api(base+'/sensores'+suffix,method,{...data,modelo:edit?.row.modelo||null});
    else if(action==='calibration'){const {sensor_id,magnitud,vigente_desde,factor,offset,minimo,maximo,incertidumbre}=data;await api(base+'/sensores/'+encodeURIComponent(sensor_id)+'/calibraciones','POST',{vigente_desde:utcValue(vigente_desde),vigente_hasta:null,parametros:{schema_version:1,magnitud,factor:Number(factor),offset:Number(offset),minimo:Number(minimo),maximo:Number(maximo),incertidumbre:Number(incertidumbre)}});}
    else if(action==='configuration'){let reglas,analytics;try{reglas=JSON.parse(data.reglas_json);analytics=JSON.parse(data.analytics_json);}catch{throw new Error('Reglas y umbrales deben ser JSON válido.');}await api(base+'/configuraciones','POST',{vigente_desde:utcValue(data.vigente_desde),parametros:{schema_version:1,cadencia_s:Number(data.cadencia_s),desconexion_s:Number(data.desconexion_s),reglas,analytics}});}
    else if(action==='link'){const linked=await api(base+'/vinculaciones','POST',data);await render();notice('Equipo vinculado. Modelo: '+(linked.modelo_nombre||'sin clasificar')+' · Revisión: '+(linked.revision_hardware||'no registrada'));return;}
  }
  await render();notice('Operación completada.');
}
function busy(value){portal.busy=value;document.querySelectorAll('button,#org,#installation').forEach(b=>b.disabled=value);}
document.addEventListener('submit',async event=>{const form=event.target;if(!form.dataset.action)return;event.preventDefault();if(portal.busy)return;busy(true);notice('Procesando…');try{await submit(form.dataset.action,Object.fromEntries(new FormData(form)));form.querySelectorAll('input[type=password]').forEach(i=>i.value='');enhancePasswordFields(form);if(form.dataset.action==='analytics')notice('Consulta completada.');}catch(error){if(form.dataset.action==='analytics'&&$('analysis'))$('analysis').innerHTML='<p>Consulta no disponible. Revisa el mensaje y vuelve a intentar.</p>';notice(error.message,true);}finally{busy(false);if($('export-report'))$('export-report').disabled=!portal.report.length;}});
document.addEventListener('click',async event=>{const button=event.target.closest('button');if(!button)return;try{
  if(button.dataset.tab){portal.tab=button.dataset.tab;await render();}
  if(button.dataset.editKind&&admin()){const kind=button.dataset.editKind,row=portal.resources[kind].find(r=>r.id===button.dataset.editId);const action={reservorios:'reservoir',puntos:'point',sensores:'sensor'}[kind];const f=document.querySelector(`[data-action="${action}"]`);portal.edit={action,id:row.id,row};for(const input of f.querySelectorAll('input,select'))if(input.name in row)input.value=row[input.name]??'';f.querySelector('h2').textContent='Editar recurso '+row.id;f.scrollIntoView({block:'center'});f.querySelector('input').focus();notice('Editando. Vuelve a Infraestructura para cancelar.');}
  if(button.id==='logout'){button.disabled=true;try{await api('/auth/logout','POST');clearSession();notice('Sesión cerrada.');}finally{button.disabled=false;}}
  if(button.dataset.deactivate&&admin()&&confirm('¿Confirmas la baja de este recurso? Se conservará su historial.')){await api(sitePath()+'/'+button.dataset.deactivate,'DELETE');await render();}
  if(button.dataset.member&&admin()){const role=prompt('Nuevo rol: administrador, operador, analista o lector');if(!role)return;if(!['administrador','operador','analista','lector'].includes(role))throw new Error('Rol inválido.');await api(orgPath()+'/miembros/'+button.dataset.member,'PATCH',{rol:role});await organizations();}
  if(button.dataset.memberActive&&admin()&&confirm('¿Confirmas el cambio de acceso del miembro?')){await api(orgPath()+'/miembros/'+button.dataset.memberActive,'PATCH',{activo:button.dataset.active==='true'});await organizations();}
  if(button.dataset.revokeInvite&&admin()&&confirm('¿Revocar esta invitación pendiente?')){await api(orgPath()+'/invitaciones/'+encodeURIComponent(button.dataset.revokeInvite),'DELETE');await render();notice('Invitación revocada.');}
  if(button.dataset.alertId&&operator()){await api('/analytics/alerts/'+button.dataset.alertId+'?'+portal.query,'PATCH',{estado:button.dataset.alertState});button.parentElement.textContent='Actualizada. Vuelve a consultar para ver el estado.';}
  if(button.dataset.incidentId&&operator()){await api('/analytics/incidents/'+encodeURIComponent(button.dataset.incidentId)+'?'+portal.query,'PATCH',{estado:button.dataset.incidentState});button.parentElement.textContent='Actualizado. Vuelve a consultar para ver el estado.';}
  if(button.id==='export-report'){const blob=new Blob(['\ufeff'+csv(portal.report)],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='consumo-'+portal.installation+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
}catch(error){notice(error.message,true);}});
enhancePasswordFields();
$('org')?.addEventListener('change',async()=>{const generation=++portal.generation;portal.org=$('org').value;portal.role=portal.orgs.find(o=>o.id===portal.org)?.mi_rol||'';portal.installation='';portal.report=[];$('content').innerHTML='';$('installation').innerHTML=options([]);try{if(portal.org){const rows=await listing(orgPath()+'/instalaciones');if(generation!==portal.generation)return;$('installation').innerHTML=options(rows.filter(r=>r.activo));}await render();}catch(error){notice(error.message,true);}});
$('installation')?.addEventListener('change',()=>{portal.installation=$('installation').value;render();});
const challengeToken=new URLSearchParams((location.search.slice(1)||'')+'&'+(location.hash.slice(1)||'')).get('token');
if(challengeToken){const challenge=document.querySelector('[data-action=challenge] input[name=token]');if(challenge){challenge.value=challengeToken;}if(/recuperar(_password|-password)?$/i.test(location.pathname)||location.hash==='#recuperar'){const purpose=document.querySelector('[data-action=challenge] select[name=purpose]');if(purpose)purpose.value='recuperar';}history.replaceState(null,'',location.pathname);const details=document.querySelector('details');if(details){details.open=true;}}
if(location.hash==='#recuperar'){const details=document.querySelector('details');if(details){details.open=true;}document.querySelector('[data-action=mail] input[name=email]')?.focus();}
if(location.hash==='#registro')document.querySelector('[data-action=register] input[name=nombre]')?.focus();
if(document.cookie.split('; ').some(cookie=>cookie.startsWith('csrf_token='))){
  api('/auth/web/refresh','POST').then(async result=>{
    portal.token=result.access_token;portal.user=result.usuario;
    $('account').hidden=true;$('workspace').hidden=false;$('logout').hidden=false;
    $('identity').textContent=result.usuario.nombre;
    await organizations();notice('Sesión restaurada.');
  }).catch(()=>{});
}
