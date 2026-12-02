/* Vistas operativas. Los paneles originales se conservan como demostración explícita. */
const operationalPages = [
  ['dashboard','home','Resumen'], ['patrones','waves','Patrones de consumo'],
  ['predicciones','gauge','Predicción operativa'], ['riesgos','bell','Riesgo futuro'],
  ['alertas','history','Alertas predictivas'], ['historial','history','Historial y métricas'],
  ['configuracion','settings','Configuración']
];
const variableLabels = {nivel_cm:'Nivel del reservorio (cm)', consumo_l:'Consumo (L/h)', presion_kpa:'Presión (kPa)', caudal_lmin:'Caudal (L/min)', ph:'pH', turbidez_ntu:'Turbidez (NTU)'};
let analyticsBusy = false;
let analyticsError = '';
let analyticsUpdated = null;
let analyticsGeneration = 0;
let alertPage = 0;
let alertFilters = {estado:'',severidad:'',tipo_alerta:''};
const uiOptions = (items, selected) => items.map(([v,l])=>`<option value="${escapeHtml(v)}" ${String(v)===String(selected)?'selected':''}>${escapeHtml(l)}</option>`).join('');
function analyticsShell() {
  const s=analyticsSession||{days:'14',horizon:'24',variable:''};
  return `<section class="analytics-workspace" data-view="${escapeHtml(location.hash.slice(1)||'dashboard')}">
    <div class="analytics-hero"><div><span class="eyebrow">YAKU INSIGHT · FUENTE ${s.origin==='simulado'?'SIMULADA':'REAL'}</span><h2>Datos para un futuro más sostenible.</h2><p>${s.origin==='simulado'?'Escenario simulado de solo lectura. No representa mediciones de campo ni acciona equipos.':'Comprende tus patrones, anticipa riesgos y toma decisiones con información de tu instalación.'}</p></div><div class="hero-brand"><img src="assets/yaku-mark-derived.png" alt="Símbolo de Yaku Insight" width="108" height="108"><span class="connection-pill">Instalación conectada</span></div></div>
    <section class="card connection-panel"><div class="analytics-controls"><label>Organización<select id="dashboard-org">${dashOptions(dashboardState.orgs)}</select></label><label>Instalación<select id="dashboard-installation">${dashOptions(dashboardState.installations)}</select></label><a class="secondary-button" href="/dashboard/configuraciones${s.origin==='simulado'?'?origen=simulado':''}">Configurar sistema</a></div></section>
    <section class="card live-panel" id="live-panel" aria-live="polite">${liveHtml||'<p class="live-empty">Consultando el equipo en vivo…</p>'}</section>
    <form id="analytics-filters" class="card analytics-controls filter-bar">
      <label>Origen de datos<select name="origin">${uiOptions([['real','Real'],['simulado','Simulado']],s.origin||'real')}</select></label>
      <label>Historia<select name="days">${uiOptions([['7','7 días'],['14','14 días'],['30','30 días'],['90','90 días']],s.days)}</select></label>
      <label>Horizonte<select name="horizon">${uiOptions([['6','6 horas'],['12','12 horas'],['24','24 horas']],s.horizon)}</select></label>
      <label>Variable<select name="variable">${uiOptions([['','Todas las variables'],...Object.entries(variableLabels)],s.variable||'')}</select></label>
      <label>Desde (opcional)<input type="datetime-local" name="from" value="${escapeHtml(s.from||'')}"></label>
      <label>Hasta (opcional)<input type="datetime-local" name="to" value="${escapeHtml(s.to||'')}"></label>
      <button type="submit">Aplicar filtros</button>
      <button type="button" id="analytics-run">Calcular y guardar alertas</button>
    </form>
    <div id="analytics-feedback" role="status" aria-live="polite"></div>
    <div id="analytics-results" class="card analytics-card" aria-live="polite"><div class="analytics-empty"><span>◷</span><h3>Tu instalación, en perspectiva</h3><p>Conecta una instalación para consultar su historial. Sin conexión no se calculan predicciones.</p><p>Necesitas historia continua y válida. Si no alcanza, verás “historial insuficiente”.</p></div></div>
    <section class="card analytics-alerts-panel"><div class="section-heading"><div><span class="eyebrow">SEGUIMIENTO</span><h2>Alertas guardadas</h2></div><span id="analytics-alert-count"></span></div>
      <form id="analytics-alert-filters" class="analytics-controls"><label>Estado<select name="estado">${uiOptions([['','Todos'],['activa','Activas'],['resuelta','Resueltas'],['ignorada','Ignoradas']],alertFilters.estado)}</select></label><label>Severidad<select name="severidad">${uiOptions([['','Todas'],['low','Baja'],['medium','Media'],['high','Alta'],['critical','Crítica']],alertFilters.severidad)}</select></label><label>Tipo<select name="tipo_alerta">${uiOptions([['','Todos'],['nivel_bajo','Nivel bajo'],['consumo_alto','Consumo alto'],['presion_baja','Presión baja'],['fuga_posible','Posible fuga'],['calidad_agua','Calidad de agua'],['sensor_anomalo','Sensor anómalo']],alertFilters.tipo_alerta)}</select></label><button ${analyticsSession?'':'disabled'}>Filtrar alertas</button></form>
      <div id="analytics-alert-list"></div><div class="alert-pagination"><button id="analytics-prev">Anterior</button><span id="analytics-page"></span><button id="analytics-next">Siguiente</button></div></section>
    <section class="card analytics-incidents-panel"><div class="section-heading"><div><span class="eyebrow">EVALUACIÓN DE EVENTOS</span><h2>Incidentes observados</h2></div></div><p>Clasifica lo ocurrido para medir alertas futuras con eventos confirmados. Tu respuesta no reescribe esta alerta.</p><div id="analytics-incidents-list"></div></section>
    <p class="analytics-disclaimer">La probabilidad no está disponible porque el motor no está calibrado. Los rangos son orientativos y no calibrados. La ausencia de alertas no garantiza ausencia de riesgo.</p>
  </section>`;
}
/* Lecturas en vivo: última medición por sensor (endpoint /resumen), cada 2 s. */
const liveLabels={caudal_lmin:['Caudal','L/min',1],nivel_cm:['Nivel del tanque','cm',1],presion_kpa:['Presión','kPa',0],ph:['pH','',2],turbidez_ntu:['Turbidez','NTU',2]};
let liveHtml='';
async function refreshLivePanel(){
  const el=document.getElementById('live-panel');
  if(!el||!analyticsSession||!dashboardState.org||!dashboardState.installation||document.hidden)return;
  try{
    const data=await dashboardApi(dashboardSitePath()+'/resumen?origen='+encodeURIComponent(analyticsSession.origin));
    const rows=(data.datos||[]).filter(r=>r.magnitud!=null||r.canal!=='totalizador');  // el totalizador alimenta el consumo, no es una lectura instantánea
    const last=rows.map(r=>r.ultima_comunicacion).filter(Boolean).sort().pop();
    const age=last?Math.max(0,Math.round((Date.now()-new Date(last))/1000)):null;
    const online=age!==null&&age<60;
    const ago=age===null?'sin comunicación':age<60?`hace ${age} s`:age<3600?`hace ${Math.round(age/60)} min`:new Date(last).toLocaleString();
    const u=analyticsResult?.umbrales||{};
    const limit=(m,v)=>{if(m==='nivel_cm'&&u.nivel_min_cm!=null&&v<u.nivel_min_cm)return `Bajo el mínimo (${u.nivel_min_cm} cm)`;
      if(m==='presion_kpa'&&u.presion_min_kpa!=null&&v<u.presion_min_kpa)return `Bajo el mínimo (${u.presion_min_kpa} kPa)`;
      if(m==='ph'&&u.ph_min!=null&&v<u.ph_min)return `Ácido: bajo ${u.ph_min}`;
      if(m==='ph'&&u.ph_max!=null&&v>u.ph_max)return `Alcalino: sobre ${u.ph_max}`;
      if(m==='turbidez_ntu'&&u.turbidez_max_ntu!=null&&v>u.turbidez_max_ntu)return `Sobre el máximo (${u.turbidez_max_ntu} NTU)`;return '';};
    const tiles=rows.map(r=>{const [label,unit,dec]=liveLabels[r.magnitud]||[r.canal,'',2];const ok=r.calidad==='valida'&&Number.isFinite(r.valor);const warn=ok?limit(r.magnitud,r.valor):'Sensor sin respuesta';
      return `<div class="live-tile${ok?'':' live-bad'}${ok&&warn?' live-warn':''}"><span>${escapeHtml(label)}</span><strong>${ok?r.valor.toFixed(dec):'sin dato'}${ok&&unit?` <small>${unit}</small>`:''}</strong><small>${warn?`<b>⚠ ${escapeHtml(warn)}</b> · `:''}${r.capturado_en?new Date(r.capturado_en).toLocaleTimeString():'—'}</small></div>`;}).join('');
    liveHtml=`<div class="section-heading"><div><span class="eyebrow">EN VIVO · ${escapeHtml(rows[0]?.uid||'sin equipo')}</span><h2>Lecturas del equipo</h2></div><span class="live-status ${online?'on':'off'}"><i></i>${online?'Conectado':'Sin señal'} · ${escapeHtml(ago)}</span></div>${rows.length?`<div class="live-grid">${tiles}</div>`:'<p class="live-empty">Esta instalación no tiene sensores activos para este origen de datos.</p>'}<p class="live-note">Se actualiza cada 2 s. Las gráficas usan horas completas: la lectura en vivo entra en ellas al cerrar la hora.</p>`;
    el.innerHTML=liveHtml;
  }catch(error){
    const status=el.querySelector('.live-status');
    if(status){status.className='live-status off';status.innerHTML='<i></i>Sin conexión con el API';}else el.innerHTML='<p class="live-empty">No se pudieron leer los datos en vivo.</p>';
  }
  if(typeof translateDashboardLocale==='function')translateDashboardLocale(el);
}
let liveBusy=false;
if(typeof setInterval==='function')setInterval(async()=>{if(liveBusy)return;liveBusy=true;try{await refreshLivePanel();}finally{liveBusy=false;}},2000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refreshLivePanel();});
function analyticsFeedback() {
  const el=document.getElementById('analytics-feedback');
  if(el){el.textContent=analyticsBusy?'Consultando datos de la instalación…':analyticsError||(analyticsUpdated?'Última consulta: '+analyticsUpdated.toLocaleString():'');el.dataset.error=String(Boolean(analyticsError));}
  document.querySelectorAll('.analytics-workspace button').forEach(b=>{if(analyticsBusy)b.disabled=true;});
  if(typeof translateDashboardLocale==='function')translateDashboardLocale(document.body);
}
function renderSavedAlerts() {
  const target=document.getElementById('analytics-alert-list');if(!target)return;
  const severities={low:'Baja',medium:'Media',high:'Alta',critical:'Crítica'};
  target.innerHTML=analyticsAlerts.length?analyticsAlerts.map(a=>`<article class="saved-alert severity-${escapeHtml(a.severidad)}"><div><span class="pill">${escapeHtml(severities[a.severidad]||a.severidad)}</span> <span class="alert-state">${escapeHtml(a.estado)}</span><h3>${escapeHtml(a.mensaje)}</h3><p>Punto ${escapeHtml(a.punto_id)} · ${escapeHtml(new Date(a.fecha_estimada).toLocaleString())} · +${a.ventana_horas} h</p><small>${a.probabilidad_metodo==='calibrada'&&Number.isFinite(a.probabilidad)?`Probabilidad calibrada ${(a.probabilidad*100).toFixed(0)}%`:'Probabilidad no disponible (sin calibración)'} · Banda orientativa ${a.limite_inferior.toFixed(2)}–${a.limite_superior.toFixed(2)}</small></div><div class="alert-actions"><button data-analytics-detail="${escapeHtml(a.id)}">Ver detalle</button>${[['activa','Reactivar'],['resuelta','Resolver'],['ignorada','Ignorar']].filter(([state])=>state!==a.estado).map(([state,label])=>`<button data-analytics-alert="${escapeHtml(a.id)}" data-state="${state}">${label}</button>`).join('')}</div></article>`).join(''):`<div class="analytics-empty"><h3>${analyticsSession?'Sin alertas en esta consulta':'Conecta una instalación'}</h3><p>${analyticsSession?'Ajusta los filtros o calcula y guarda una ejecución para iniciar el seguimiento.':'Aquí aparecerán las alertas persistidas, con su estado y fecha estimada.'}</p></div>`;
  document.getElementById('analytics-alert-count').textContent=analyticsAlerts.length+' en esta página';
  document.getElementById('analytics-page').textContent='Página '+(alertPage+1);
  document.getElementById('analytics-prev').disabled=analyticsBusy||alertPage===0||!analyticsSession;
  document.getElementById('analytics-next').disabled=analyticsBusy||analyticsAlerts.length<20||!analyticsSession;
  if(typeof translateDashboardLocale==='function')translateDashboardLocale(document.body);
}
function operationalRoute() {
  let page=location.pathname==='/dashboard/configuraciones'?'configuracion':location.hash.slice(1)||'dashboard';if(!operationalPages.some(p=>p[0]===page))page='dashboard';
  const entry=operationalPages.find(p=>p[0]===page);
  document.getElementById('navigation').innerHTML=operationalPages.map(([id,ico,label])=>{const q=/[?&]origen=simulado(&|$)/.test(location.search||'')?'?origen=simulado':'';const href=id==='configuracion'?'/dashboard/configuraciones'+q:'/dashboard'+q+'#'+id;return `<a href="${href}" class="nav-link ${id===page?'active':''}" ${id===page?'aria-current="page"':''}>${icon(ico)}<span>${label}</span></a>`;}).join('');
  document.getElementById('page-title').textContent=entry[2];
  document.getElementById('page-subtitle').textContent=page==='configuracion'?'Administra tu cuenta y tu sistema.':'Analítica del sistema hídrico · Datos reales, tendencias y seguimiento.';
  document.title='Yaku Insight · '+entry[2];
  document.getElementById('metrics').hidden=true;document.getElementById('metrics').style.display='none';
  const content=document.getElementById('page-content');
  if(page==='configuracion')content.innerHTML=dashboardSettingsPage();
  else if(!analyticsSession)content.innerHTML=dashboardEmptyState();
  else content.innerHTML=analyticsShell();
  const orgSelect=document.getElementById('dashboard-org'),siteSelect=document.getElementById('dashboard-installation');if(orgSelect)orgSelect.value=dashboardState.org;if(siteSelect)siteSelect.value=dashboardState.installation;
  document.getElementById('date-label').textContent=new Date().toLocaleDateString(document.documentElement?.lang==='en'?'en-US':'es-PE',{dateStyle:'long'});
  const status=document.getElementById('connection-status');if(status)status.textContent=analyticsSession?`Instalación ${analyticsSession.installation} · Datos ${analyticsSession.origin==='simulado'?'simulados':'reales'}`:'Sin instalación configurada';
  const user=document.getElementById('dashboard-user');if(user)user.textContent=dashboardState.user?.nombre||'Mi sistema';
  document.getElementById('sidebar').classList.remove('open');document.getElementById('menu-toggle').setAttribute('aria-expanded','false');
  document.body.classList.toggle('compact',settings.compact);
  if(page!=='configuracion'&&analyticsSession){refreshLivePanel();renderAnalytics();renderSavedAlerts();renderIncidentFeedback();analyticsFeedback();}
  if(page==='historial'&&analyticsResult){
    const target=document.getElementById('analytics-results');
    target.innerHTML+=`<h3>Indicadores por serie</h3><div class="table-wrap"><table><thead><tr><th>Punto / sensor</th><th>Variable</th><th>Promedio móvil</th><th>Desviación estándar</th><th>Tendencia / h</th><th>Horas</th><th>Calidad válida</th></tr></thead><tbody>${(analyticsResult.features||[]).map(f=>`<tr><td>${escapeHtml(f.punto_id)} / ${escapeHtml(f.sensor_id||'—')}</td><td>${escapeHtml(variableLabels[f.variable]||f.variable)}</td><td>${f.promedio_movil?.toFixed(2)||'—'}</td><td>${f.desviacion_estandar?.toFixed(2)||'—'}</td><td>${f.tendencia_por_hora?.toFixed(2)||'—'}</td><td>${f.muestras_horarias||0}</td><td>${f.observaciones_validas||0} / ${f.observaciones||0}</td></tr>`).join('')}</tbody></table></div>`;
  }
  if(typeof translateDashboardLocale==='function')translateDashboardLocale(document.body);
}
