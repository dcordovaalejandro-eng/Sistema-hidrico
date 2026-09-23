/* Vistas operativas. Los paneles originales se conservan como demostración explícita. */
const operationalPages = [
  ['dashboard','home','Resumen'], ['patrones','waves','Patrones de consumo'],
  ['predicciones','gauge','Predicción operativa'], ['riesgos','bell','Riesgo futuro'],
  ['alertas','history','Alertas predictivas'], ['historial','history','Historial y métricas'],
  ['reservorios','tank','Reservorios · demo'], ['sensores','wifi','Sensores · demo'],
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
  const s=analyticsSession||{api:'http://localhost:8000',installation:'',origin:'real',days:'14',horizon:demoHorizon,variable:demoVariable};
  return `<section class="analytics-workspace" data-view="${escapeHtml(location.hash.slice(1)||'dashboard')}">
    <div class="analytics-hero"><div><span class="eyebrow">YAKU INSIGHT · INTELIGENCIA HÍDRICA</span><h2>Datos para un futuro más sostenible.</h2><p>Comprende tus patrones, anticipa riesgos y toma decisiones con información clara.</p></div><div class="hero-brand"><img src="assets/yaku-mark-derived.png" alt="Símbolo de Yaku Insight" width="108" height="108"><span class="connection-pill">${analyticsSession?'Instalación conectada':demoMode?'Datos de prueba':'Sin conexión'}</span></div></div>
    ${demoMode?`<p class="demo-banner" role="note"><strong>ESCENARIO SIMULADO · NO SON DATOS REALES.</strong> ${escapeHtml(demoData.notice)} Corte: ${escapeHtml(new Date(demoData.as_of).toLocaleString())}. Predicciones y probabilidades no calibradas.</p>`:''}
    <details class="card connection-panel" ${analyticsSession||demoMode?'':'open'}><summary>Conexión a tu instalación <span>API autenticada · Token solo en memoria</span></summary>
      <form id="analytics-connect" class="analytics-controls">
        <label>Dirección de la API<input name="api" type="url" required value="${escapeHtml(s.api)}"></label>
        <label>Instalación<input name="installation" type="text" inputmode="numeric" pattern="[1-9][0-9]*" required value="${escapeHtml(s.installation)}" placeholder="ID de instalación"></label>
        <label>Token de acceso<input name="token" type="password" ${analyticsSession?'':'required'} autocomplete="off" placeholder="${analyticsSession?'Vacío: conservar sesión':'Pega tu access token'}"></label>
        <label>Origen<select name="origin">${uiOptions([['real','Datos reales'],['simulado','Datos simulados']],s.origin)}</select></label>
        <div class="connection-actions">
          <button class="primary-button" type="submit">Conectar y consultar</button>
          <button type="button" id="analytics-demo-toggle" class="secondary-button">${analyticsSession || demoMode ? 'Usar datos de prueba' : 'Probar con demo'}</button>
          ${analyticsSession?'<button type="button" id="analytics-disconnect">Desconectar</button>':''}
        </div>
      </form><p class="connection-help">Obtén el token con el inicio de sesión de la API. Las consultas respetan los permisos de tu organización.</p></details>
    <form id="analytics-filters" class="card analytics-controls filter-bar">
      <label>Historia<select name="days" ${demoMode?'disabled':''}>${uiOptions([['7','7 días'],['10','10 días · demo'],['14','14 días'],['30','30 días'],['90','90 días']],demoMode?'10':s.days)}</select></label>
      <label>Horizonte<select name="horizon">${uiOptions([['6','6 horas'],['12','12 horas'],['24','24 horas']],s.horizon)}</select></label>
      <label>Variable<select name="variable">${uiOptions([['','Todas las variables'],...Object.entries(variableLabels)],s.variable||'')}</select></label>
      <label>Desde (opcional)<input type="datetime-local" name="from" value="${escapeHtml(s.from||'')}" ${demoMode?'disabled':''}></label>
      <label>Hasta (opcional)<input type="datetime-local" name="to" value="${escapeHtml(s.to||'')}" ${demoMode?'disabled':''}></label>
      <button type="submit" ${analyticsSession||demoMode?'':'disabled'}>Aplicar filtros</button>
      <button type="button" id="analytics-run" ${analyticsSession?'':'disabled'}>Calcular y guardar alertas</button>
    </form>
    <div id="analytics-feedback" role="status" aria-live="polite"></div>
    <div id="analytics-results" class="card analytics-card" aria-live="polite"><div class="analytics-empty"><span>◷</span><h3>Tu instalación, en perspectiva</h3><p>Conecta una instalación para consultar su historial. Sin conexión no se calculan predicciones.</p><p>Necesitas historia continua y válida. Si no alcanza, verás “historial insuficiente”.</p></div></div>
    <section class="card analytics-alerts-panel"><div class="section-heading"><div><span class="eyebrow">SEGUIMIENTO</span><h2>Alertas guardadas</h2></div><span id="analytics-alert-count"></span></div>
      <form id="analytics-alert-filters" class="analytics-controls"><label>Estado<select name="estado">${uiOptions([['','Todos'],['activa','Activas'],['resuelta','Resueltas'],['ignorada','Ignoradas']],alertFilters.estado)}</select></label><label>Severidad<select name="severidad">${uiOptions([['','Todas'],['low','Baja'],['medium','Media'],['high','Alta'],['critical','Crítica']],alertFilters.severidad)}</select></label><label>Tipo<select name="tipo_alerta">${uiOptions([['','Todos'],['nivel_bajo','Nivel bajo'],['consumo_alto','Consumo alto'],['presion_baja','Presión baja'],['fuga_posible','Posible fuga'],['calidad_agua','Calidad de agua'],['sensor_anomalo','Sensor anómalo']],alertFilters.tipo_alerta)}</select></label><button ${analyticsSession?'':'disabled'}>Filtrar alertas</button></form>
      <div id="analytics-alert-list"></div><div class="alert-pagination"><button id="analytics-prev">Anterior</button><span id="analytics-page"></span><button id="analytics-next">Siguiente</button></div></section>
    <p class="analytics-disclaimer">Las probabilidades e intervalos son heurísticos, aún no calibrados. La ausencia de alertas no garantiza ausencia de riesgo.</p>
  </section>`;
}
function analyticsFeedback() {
  const el=document.getElementById('analytics-feedback');
  if(el){el.textContent=analyticsBusy?'Consultando datos de la instalación…':analyticsError||(demoMode&&demoData?'Escenario sintético fijo · corte '+new Date(demoData.as_of).toLocaleString():analyticsUpdated?'Última consulta: '+analyticsUpdated.toLocaleString():'');el.dataset.error=String(Boolean(analyticsError));}
  document.querySelectorAll('.analytics-workspace button').forEach(b=>{if(analyticsBusy)b.disabled=true;});
}
function renderSavedAlerts() {
  const target=document.getElementById('analytics-alert-list');if(!target)return;
  const severities={low:'Baja',medium:'Media',high:'Alta',critical:'Crítica'};
  target.innerHTML=analyticsAlerts.length?analyticsAlerts.map(a=>`<article class="saved-alert severity-${escapeHtml(a.severidad)}"><div><span class="pill">${escapeHtml(severities[a.severidad]||a.severidad)}</span> <span class="alert-state">${escapeHtml(a.estado)}</span><h3>${escapeHtml(a.mensaje)}</h3><p>Punto ${escapeHtml(a.punto_id)} · ${escapeHtml(new Date(a.fecha_estimada).toLocaleString())} · +${a.ventana_horas} h</p><small>Probabilidad heurística ${(a.probabilidad*100).toFixed(0)}% · Rango ${a.limite_inferior.toFixed(2)}–${a.limite_superior.toFixed(2)}</small></div><div class="alert-actions"><button data-analytics-detail="${escapeHtml(a.id)}">Ver detalle</button>${[['activa','Reactivar'],['resuelta','Resolver'],['ignorada','Ignorar']].filter(([state])=>state!==a.estado).map(([state,label])=>`<button data-analytics-alert="${escapeHtml(a.id)}" data-state="${state}">${label}</button>`).join('')}</div></article>`).join(''):`<div class="analytics-empty"><h3>${analyticsSession?'Sin alertas en esta consulta':'Conecta una instalación'}</h3><p>${analyticsSession?'Ajusta los filtros o calcula y guarda una ejecución para iniciar el seguimiento.':'Aquí aparecerán las alertas persistidas, con su estado y fecha estimada.'}</p></div>`;
  if(demoMode)target.querySelectorAll('.alert-actions').forEach(el=>el.remove());
  document.getElementById('analytics-alert-count').textContent=analyticsAlerts.length+' en esta página';
  document.getElementById('analytics-page').textContent='Página '+(alertPage+1);
  document.getElementById('analytics-prev').disabled=analyticsBusy||alertPage===0||!analyticsSession;
  document.getElementById('analytics-next').disabled=analyticsBusy||analyticsAlerts.length<20||!analyticsSession;
}
function operationalRoute() {
  let page=location.hash.slice(1)||'dashboard';if(!operationalPages.some(p=>p[0]===page))page='dashboard';
  const entry=operationalPages.find(p=>p[0]===page),demo=['reservorios','sensores'].includes(page);
  document.getElementById('navigation').innerHTML=operationalPages.map(([id,ico,label])=>`<a href="#${id}" class="nav-link ${id===page?'active':''}" ${id===page?'aria-current="page"':''}>${icon(ico)}<span>${label}</span></a>`).join('');
  document.getElementById('page-title').textContent=entry[2];
  document.getElementById('page-subtitle').textContent=demo?'Escenario ilustrativo · Sin conexión a equipos reales.':'Analítica del sistema hídrico · Datos, tendencias y seguimiento.';
  document.title='Yaku Insight · '+entry[2];
  document.getElementById('metrics').hidden=true;document.getElementById('metrics').style.display='none';
  const content=document.getElementById('page-content');
  if(page==='reservorios')content.innerHTML=`<p class="demo-banner">Demostración: todos los valores de esta vista son ejemplos.</p><div class="dashboard-top">${tank()}${control()}${mapCard()}</div>`;
  else if(page==='sensores')content.innerHTML=`<p class="demo-banner">Sensores de ejemplo. No son lecturas de la instalación conectada.</p><div class="standalone">${sensorCard()}</div>`;
  else if(page==='configuracion')content.innerHTML=`${analyticsShell()}${settingsPage()}`;
  else content.innerHTML=analyticsShell();
  document.getElementById('date-label').textContent=new Date().toLocaleDateString('es-PE',{dateStyle:'long'});
  const status=document.getElementById('connection-status');if(status)status.textContent=demo?'Vista de demostración':analyticsSession?`Instalación ${analyticsSession.installation} · Origen ${analyticsSession.origin}`:demoMode?'Escenario sintético · Sin sensores conectados':'Analítica · Sin instalación conectada';
  document.getElementById('sidebar').classList.remove('open');document.getElementById('menu-toggle').setAttribute('aria-expanded','false');
  document.body.classList.toggle('compact',settings.compact);
  if(!demo){renderAnalytics();renderSavedAlerts();analyticsFeedback();}
  if(page==='historial'&&analyticsResult){
    const target=document.getElementById('analytics-results');
    target.innerHTML+=`<h3>Indicadores por serie</h3><div class="table-wrap"><table><thead><tr><th>Punto / sensor</th><th>Variable</th><th>Promedio móvil</th><th>Desviación estándar</th><th>Tendencia / h</th><th>Horas</th><th>Calidad válida</th></tr></thead><tbody>${(analyticsResult.features||[]).map(f=>`<tr><td>${escapeHtml(f.punto_id)} / ${escapeHtml(f.sensor_id||'—')}</td><td>${escapeHtml(variableLabels[f.variable]||f.variable)}</td><td>${f.promedio_movil?.toFixed(2)||'—'}</td><td>${f.desviacion_estandar?.toFixed(2)||'—'}</td><td>${f.tendencia_por_hora?.toFixed(2)||'—'}</td><td>${f.muestras_horarias||0}</td><td>${f.observaciones_validas||0} / ${f.observaciones||0}</td></tr>`).join('')}</tbody></table></div>`;
  }
}

