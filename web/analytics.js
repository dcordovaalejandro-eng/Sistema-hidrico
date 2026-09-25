/* Token de acceso exclusivamente en memoria. */
let analyticsSession = null;
let analyticsResult = null;
let analyticsAlerts = [];
let demoData = null;
let demoMode = false;
let demoHorizon = '24';
let demoVariable = '';
function selectDemo() {
  if (!demoData || analyticsSession) return;
  demoMode = true;
  const run = demoData.runs[demoHorizon];
  analyticsResult = {...run, predicciones: run.predicciones.filter(p => !demoVariable || p.variable === demoVariable)};
  analyticsAlerts = run.alertas;
  analyticsUpdated = new Date(demoData.as_of);
  route();
}
async function loadDemoData() {
  try {
    const response = await fetch('data/demo.json', {cache:'no-store'});
    if (!response.ok) throw new Error('No se pudo abrir el escenario de prueba.');
    const data = await response.json();
    if (data.schema_version !== 1 || !data.runs?.['24']) throw new Error('Formato del escenario de prueba no compatible.');
    demoData = data;
    selectDemo();
  } catch (error) {
    if (!analyticsSession) {analyticsError = 'Demo no disponible: ' + error.message; route();}
  }
}
function analyticsCard() { return analyticsShell(); }
function analyticsPlot(series, fields, label) {
  const values = series.flatMap(r => fields.map(([key]) => r[key])).filter(Number.isFinite);
  if (!values.length) return '<p>Historial insuficiente para graficar.</p>';
  const max = Math.max(...values, 1), min = Math.min(...values, 0), range = max-min || 1;
  const x = i => 45+i*560/Math.max(1,series.length-1), y = v => 145-(v-min)/range*120;
  const lines = fields.map(([key,color]) => {
    let segments=[], current=[];
    series.forEach((r,i) => { if(Number.isFinite(r[key])) current.push(`${x(i)},${y(r[key])}`); else {segments.push(current);current=[];} });
    segments.push(current);
    return segments.filter(s=>s.length).map(s=>`<polyline points="${s.join(' ')}" stroke="${color}" fill="none" stroke-width="2"/>`).join('');
  }).join('');
  const date = r => escapeHtml(new Date(r.fecha||r.fecha_estimada).toLocaleString());
  return `<svg viewBox="0 0 640 185" role="img" aria-label="${escapeHtml(label)}"><text x="2" y="22">${max.toFixed(1)}</text><text x="2" y="145">${min.toFixed(1)}</text>${lines}<text x="45" y="170">${date(series[0])}</text><text x="605" y="170" text-anchor="end">${date(series.at(-1))}</text></svg>`;
}
function renderAnalytics() {
  const container=document.getElementById('analytics-results');
  if(!container||!analyticsResult)return;
  const data=analyticsResult, predictions=data.predicciones||[], patterns=data.patrones||[];

  const risks=data.alertas||[];
  const risk=risks.some(a=>a.severidad==='critical')?'crítico':risks.some(a=>a.severidad==='high')?'riesgo':risks.length?'atento':predictions.length?'normal':'sin datos';
  container.dataset.risk=risk;
  const probability=a=>a?`${(a.probabilidad*100).toFixed(0)}% (heurística)`:'No estimada';
  container.innerHTML=`<p>Instalación ${escapeHtml(data.instalacion_id)} · ${escapeHtml(data.origen)} · ${escapeHtml(data.estado)} · Estado: <strong>${risk}</strong></p>
    <div class="analytics-summary"><div>Riesgo de nivel bajo<strong>${probability(risks.find(a=>a.tipo_alerta==='nivel_bajo'))}</strong></div><div>Consumo esperado (última hora completa)<strong>${patterns.length?patterns.map(p=>`Punto ${escapeHtml(p.punto_id)}: ${p.consumo_esperado.toFixed(1)} L`).join('<br>'):'Historial insuficiente'}</strong></div><div>Probabilidad de falla<strong>No calibrada</strong></div><div>Recomendación<strong>${escapeHtml(risks[0]?.mensaje||(predictions.length?'Revisar tendencias y umbrales.':'Reunir historia continua y válida.'))}</strong></div></div>
    <div class="patterns-section"><h3>Patrones de consumo</h3>${patterns.map(p=>`<section><p>Punto ${escapeHtml(p.punto_id)} · ${escapeHtml(p.categoria)} · Real: ${p.consumo_real.toFixed(1)} L · Esperado: ${p.consumo_esperado.toFixed(1)} L · Desviación: ${p.desviacion.toFixed(1)} L</p><div class="pattern-stats"><span>Media diaria<strong>${p.promedio_diario_l==null?'Sin días completos':p.promedio_diario_l.toFixed(1)+' L'}</strong></span><span>Consumo nocturno<strong>${p.consumo_nocturno_promedio_hora_l==null?'Sin datos':p.consumo_nocturno_promedio_hora_l.toFixed(1)+' L/h'}</strong></span><span>Pico observado<strong>${p.pico_consumo_l?.toFixed(1)||'—'} L/h</strong></span></div><p class="interval-note">Intervalo: ${escapeHtml(new Date(p.inicio).toLocaleString())} – ${escapeHtml(new Date(p.fin).toLocaleString())}</p>${analyticsPlot(p.comparacion,[['real','#0B3D91'],['esperado','#F4A7B9']],'Real azul y esperado naranja, litros por hora')}</section>`).join('')||'<p>Historial insuficiente.</p>'}
    </div><div class="predictions-section"><h3>Predicción operativa</h3><p>Azul: historia. Rosa: estimación. Verde: límites de incertidumbre no calibrados.</p>
    <div class="analytics-charts">${predictions.map(p=>`<section><h4>${escapeHtml(variableLabels[p.variable]||p.variable)} · Punto ${escapeHtml(p.punto_id)}${p.sensor_id?' · Sensor '+escapeHtml(p.sensor_id):''}</h4><p>+${p.horizonte} h: ${p.estimado.toFixed(2)} [${p.limite_inferior.toFixed(2)}, ${p.limite_superior.toFixed(2)}]</p>${analyticsPlot([...p.historial,...p.serie],[['valor','#0B3D91'],['estimado','#F4A7B9'],['limite_inferior','#4F8A58'],['limite_superior','#4F8A58']],'Histórico y pronóstico con intervalo')}<p>MAE: ${p.metricas.mae.toFixed(2)} · Baseline: ${p.metricas.mae_baseline.toFixed(2)} · ${p.metricas.muestras_evaluacion} evaluaciones</p></section>`).join('')||'<p>Historial insuficiente.</p>'}</div>
    </div><div class="risks-section"><h3>Riesgos calculados</h3>${risks.map(a=>`<div class="analytics-alert"><strong>${escapeHtml(a.severidad)} · ${probability(a)}</strong><p>${escapeHtml(a.mensaje)}</p><small>${escapeHtml(new Date(a.fecha_estimada).toLocaleString())} · ${a.ventana_horas} h · Rango [${a.limite_inferior.toFixed(2)}, ${a.limite_superior.toFixed(2)}]</small></div>`).join('')||'<p>No se detectaron riesgos con la historia y los umbrales disponibles.</p>'}</div>`;
}

async function analyticsFetch(path,method='GET',body,session=analyticsSession,extra={}) {
  if(!session) throw new Error('Conecta primero una instalación.');
  const end=session.to?new Date(session.to):new Date();
  const start=session.from?new Date(session.from):new Date(end.getTime()-session.days*86400000);
  const query=new URLSearchParams({instalacion_id:session.installation,origen:session.origin,horizonte:session.horizon,desde:start.toISOString(),hasta:end.toISOString(),...extra});
  if(path==='predictions'&&session.variable)query.set('variable',session.variable);
  const response=await fetch(`${session.api}/api/v1/analytics/${path}?${query}`,{method,headers:{Authorization:`Bearer ${session.token}`,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(30000),redirect:'error'});
  if(!response.ok)throw new Error(({401:'Sesión vencida o token inválido.',403:'Tu rol no permite esta acción.',404:'Instalación o alerta no disponible.',422:'Revisa los filtros: rango válido de hasta 90 días, sin fechas futuras.',503:'Servicio no disponible. Revisa la conexión y la migración 005.'})[response.status]||`Error de la API (${response.status}).`);
  return response.json();
}
function alertQuery(){return {...Object.fromEntries(Object.entries(alertFilters).filter(([,v])=>v)),limite:20,offset:alertPage*20};}
async function loadAnalytics(persist=false,alertsOnly=false) {
  const generation=++analyticsGeneration,session={...analyticsSession};
  analyticsBusy=true;analyticsError='';analyticsFeedback();
  try {
    let result=analyticsResult;
    if(!alertsOnly){
      if(persist)result=await analyticsFetch('runs','POST',undefined,session);
      else{
        const [p,f]=await Promise.all([analyticsFetch('patterns','GET',undefined,session),analyticsFetch('predictions','GET',undefined,session)]);
        result={...p,estado:f.estado==='historial insuficiente'&&p.patrones.length?'parcial':f.estado,predicciones:f.datos,alertas:f.riesgos};
      }
      if(session.variable&&result.predicciones) result={...result,predicciones:result.predicciones.filter(p=>p.variable===session.variable)};
    }
    const alerts=await analyticsFetch('alerts','GET',undefined,session,alertQuery());
    if(generation!==analyticsGeneration)return;
    analyticsResult=result;analyticsAlerts=alerts.datos;analyticsUpdated=new Date();
  } catch(error){
    if(generation!==analyticsGeneration)return;
    analyticsError=error.name==='TypeError'?'No se pudo conectar. Comprueba la API y el origen permitido (CORS).':error.message;
    if(!alertsOnly){analyticsResult=null;analyticsAlerts=[];}
  } finally {
    if(generation===analyticsGeneration){analyticsBusy=false;route();}
  }
}
document.addEventListener('submit',async event=>{
  const id=event.target.id;
  if(!['analytics-connect','analytics-filters','analytics-alert-filters'].includes(id))return;
  event.preventDefault();if(analyticsBusy)return;
  const values=Object.fromEntries(new FormData(event.target));
  if(id==='analytics-connect'){
    const url=new URL(values.api),previous=analyticsSession;
    if(url.username||url.password||(url.protocol!=='https:'&&!(url.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(url.hostname)))){
      analyticsError='Usa HTTPS o HTTP en localhost, sin credenciales en la URL.';analyticsFeedback();return;
    }
    const api=values.api.replace(/\/$/,'');
    if(!values.token&&(!previous||previous.api!==api)){analyticsError='Introduce un token para esta API.';analyticsFeedback();return;}
    analyticsSession={days:'14',horizon:'24',variable:'',...(previous||{}),...values,api,token:values.token||previous?.token};
    demoMode=false;
    analyticsResult=null;analyticsAlerts=[];alertPage=0;
    event.target.elements.token.value='';
  }else if(id==='analytics-filters'){
    if(demoMode && !analyticsSession){demoHorizon=values.horizon;demoVariable=values.variable;selectDemo();return;}
    if(!analyticsSession)return;
    const end=values.to?new Date(values.to):new Date(),start=values.from?new Date(values.from):new Date(end.getTime()-values.days*86400000);
    if(start>=end||end-start>90*86400000||end>new Date()){analyticsError='Elige un rango pasado de hasta 90 días.';analyticsFeedback();return;}
    analyticsSession={...analyticsSession,...values};alertPage=0;
  }else{alertFilters=values;alertPage=0;}
  await loadAnalytics(false,id==='analytics-alert-filters');
});
document.addEventListener('click',async event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.id==='analytics-demo-toggle'){
    analyticsGeneration++;analyticsSession=null;analyticsResult=null;analyticsAlerts=[];analyticsBusy=false;analyticsError='';analyticsUpdated=null;alertPage=0;demoMode=true;selectDemo();return;
  }
  if(button.id==='analytics-disconnect'){
    analyticsGeneration++;analyticsSession=null;analyticsResult=null;analyticsAlerts=[];analyticsBusy=false;analyticsError='';analyticsUpdated=null;alertPage=0;selectDemo();return;
  }
  if(analyticsBusy||!analyticsSession)return;
  if(button.id==='analytics-run'){await loadAnalytics(true);return;}
  if(button.id==='analytics-prev'||button.id==='analytics-next'){
    alertPage=Math.max(0,alertPage+(button.id==='analytics-next'?1:-1));await loadAnalytics(false,true);return;
  }
  if(button.dataset.analyticsDetail){
    analyticsBusy=true;analyticsFeedback();
    const generation=analyticsGeneration;
    try{
      const a=await analyticsFetch('alerts/'+button.dataset.analyticsDetail);
      if(generation!==analyticsGeneration)return;
      document.getElementById('dialog-title').textContent='Detalle de alerta predictiva';
      document.getElementById('dialog-body').innerHTML=`<p>${escapeHtml(a.mensaje)}</p><dl><dt>Estado</dt><dd>${escapeHtml(a.estado)}</dd><dt>Variable</dt><dd>${escapeHtml(variableLabels[a.variable]||a.variable)}</dd><dt>Fecha estimada</dt><dd>${escapeHtml(new Date(a.fecha_estimada).toLocaleString())}</dd><dt>Probabilidad heurística</dt><dd>${(a.probabilidad*100).toFixed(0)}% · No calibrada</dd><dt>Intervalo</dt><dd>${a.limite_inferior.toFixed(2)}–${a.limite_superior.toFixed(2)}</dd><dt>Origen</dt><dd>${escapeHtml(a.origen)}</dd></dl>`;
      document.getElementById('detail-dialog').showModal();
    }catch(error){analyticsError=error.message;}finally{analyticsBusy=false;route();}
    return;
  }
  if(button.dataset.analyticsAlert){
    analyticsBusy=true;analyticsError='';analyticsFeedback();
    try{await analyticsFetch('alerts/'+button.dataset.analyticsAlert,'PATCH',{estado:button.dataset.state});await loadAnalytics(false,true);}
    catch(error){analyticsBusy=false;analyticsError=error.message;route();}
  }
});
