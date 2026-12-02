/* Token de acceso exclusivamente en memoria. */
let analyticsSession = null;
let analyticsResult = null;
let analyticsAlerts = [];
let analyticsIncidents = [];
let incidentFeedbackMessages = {};
function analyticsCard() { return analyticsShell(); }
function forecastSelection(p) {
  const metrics=p.metricas||{};
  const accepted=metrics.promocion_candidato==='aceptada_por_filtro_online';
  const status=accepted
    ? 'Tendencia supera el filtro online; no equivale a validación de campo.'
    : 'Se conserva el baseline: la tendencia no superó todos los criterios.';
  const improvement=Number.isFinite(metrics.mejora_relativa_mae_candidato)
    ? (metrics.mejora_relativa_mae_candidato*100).toFixed(1) : '—';
  const bias=Number.isFinite(metrics.sesgo_relativo_candidato)
    ? (metrics.sesgo_relativo_candidato*100).toFixed(1) : '—';
  return `<p class="forecast-selection"><span data-i18n="${status}">${status}</span> · <span data-i18n="Mejora MAE candidata">Mejora MAE candidata</span>: ${improvement}% · <span data-i18n="Sesgo relativo candidato">Sesgo relativo candidato</span>: ${bias}%</p>`;
}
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
  const probability=a=>a?.probabilidad_metodo==='calibrada'&&Number.isFinite(a.probabilidad)?`${(a.probabilidad*100).toFixed(0)}% (calibrada)`:'No disponible (sin calibración)';
  container.innerHTML=`<p>Instalación ${escapeHtml(data.instalacion_id)} · ${escapeHtml(data.origen)} · ${escapeHtml(data.estado)} · Estado: <strong>${risk}</strong></p>
    <div class="analytics-summary"><div>Riesgo de nivel bajo<strong>${probability(risks.find(a=>a.tipo_alerta==='nivel_bajo'))}</strong></div><div>Consumo esperado (última hora completa)<strong>${patterns.length?patterns.map(p=>`Punto ${escapeHtml(p.punto_id)}: ${p.consumo_esperado.toFixed(1)} L`).join('<br>'):'Historial insuficiente'}</strong></div><div>Probabilidad de falla<strong>No disponible (sin calibración)</strong></div><div>Recomendación<strong>${escapeHtml(risks[0]?.mensaje||(predictions.length?'Revisar tendencias y umbrales.':'Reunir historia continua y válida.'))}</strong></div></div>
    <div class="patterns-section"><h3>Patrones de consumo</h3>${patterns.map(p=>`<section><p>Punto ${escapeHtml(p.punto_id)} · ${escapeHtml(p.categoria)} · Real: ${p.consumo_real.toFixed(1)} L · Esperado: ${p.consumo_esperado.toFixed(1)} L · Desviación: ${p.desviacion.toFixed(1)} L</p><div class="pattern-stats"><span>Media diaria<strong>${p.promedio_diario_l==null?'Sin días completos':p.promedio_diario_l.toFixed(1)+' L'}</strong></span><span>Consumo nocturno<strong>${p.consumo_nocturno_promedio_hora_l==null?'Sin datos':p.consumo_nocturno_promedio_hora_l.toFixed(1)+' L/h'}</strong></span><span>Pico observado<strong>${p.pico_consumo_l?.toFixed(1)||'—'} L/h</strong></span></div><p class="interval-note">Intervalo: ${escapeHtml(new Date(p.inicio).toLocaleString())} – ${escapeHtml(new Date(p.fin).toLocaleString())}</p>${analyticsPlot(p.comparacion,[['real','#0B3D91'],['esperado','#F4A7B9']],'Real azul y esperado naranja, litros por hora')}</section>`).join('')||'<p>Historial insuficiente.</p>'}
    </div><div class="predictions-section"><h3>Predicción operativa</h3><p>Azul: historia. Rosa: estimación. Verde: límites de incertidumbre no calibrados.</p>
    <div class="analytics-charts">${predictions.map(p=>`<section><h4>${escapeHtml(variableLabels[p.variable]||p.variable)} · Punto ${escapeHtml(p.punto_id)}${p.sensor_id?' · Sensor '+escapeHtml(p.sensor_id):''}</h4><p>+${p.horizonte} h: ${p.estimado.toFixed(2)} [${p.limite_inferior.toFixed(2)}, ${p.limite_superior.toFixed(2)}]</p><small>Intervalo orientativo - banda heuristica no calibrada</small>${analyticsPlot([...p.historial,...p.serie],[['valor','#0B3D91'],['estimado','#F4A7B9'],['limite_inferior','#4F8A58'],['limite_superior','#4F8A58']],'Histórico y pronóstico con intervalo')}<p>MAE: ${p.metricas.mae.toFixed(2)} · Baseline: ${p.metricas.mae_baseline.toFixed(2)} · ${p.metricas.muestras_evaluacion} evaluaciones</p>${forecastSelection(p)}</section>`).join('')||'<p>Historial insuficiente.</p>'}</div>
    </div><div class="risks-section"><h3>Riesgos calculados</h3>${risks.map(a=>`<div class="analytics-alert"><strong>${escapeHtml(a.severidad)} · ${probability(a)}</strong><p>${escapeHtml(a.mensaje)}</p><small>${escapeHtml(new Date(a.fecha_estimada).toLocaleString())} · ${a.ventana_horas} h · Rango [${a.limite_inferior.toFixed(2)}, ${a.limite_superior.toFixed(2)}]</small></div>`).join('')||'<p>No se detectaron riesgos con la historia y los umbrales disponibles.</p>'}</div>`;
}

async function analyticsFetch(path,method='GET',body,session=analyticsSession,extra={},retry=true) {
  if(!session) throw new Error('Conecta primero una instalación.');
  const end=session.to?new Date(session.to):new Date();
  const start=session.from?new Date(session.from):new Date(end.getTime()-session.days*86400000);
  const query=new URLSearchParams({instalacion_id:session.installation,origen:session.origin,horizonte:session.horizon,desde:start.toISOString(),hasta:end.toISOString(),...extra});
  if((path==='predictions'||path==='overview')&&session.variable)query.set('variable',session.variable);
  const response=await fetch(`${session.api}/api/v1/analytics/${path}?${query}`,{method,headers:{Authorization:`Bearer ${session.token}`,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(30000),redirect:'error'});
  if(response.status===401&&retry&&typeof restoreDashboardSession==='function'){
    await restoreDashboardSession();
    analyticsSession={...analyticsSession,token:dashboardState.token};
    return analyticsFetch(path,method,body,{...session,token:dashboardState.token},extra,false);
  }
  if(!response.ok)throw new Error(({401:'Sesión vencida o token inválido.',403:'Tu rol no permite esta acción.',404:'Instalación o alerta no disponible.',422:'Revisa los filtros: rango válido de hasta 90 días, sin fechas futuras.',503:'Servicio no disponible. Revisa la conexión y el esquema de la base de datos.'})[response.status]||`Error de la API (${response.status}).`);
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
      else result=await analyticsFetch('overview','GET',undefined,session);
      if(session.variable&&result.predicciones) result={...result,predicciones:result.predicciones.filter(p=>p.variable===session.variable)};
    }
    const alerts=await analyticsFetch('alerts','GET',undefined,session,alertQuery());
    const incidents=await analyticsFetch('incidents','GET',undefined,session,{limite:20,offset:0});
    if(generation!==analyticsGeneration)return;
    analyticsResult=result;analyticsAlerts=alerts.datos;analyticsIncidents=incidents.datos;analyticsUpdated=new Date();
  } catch(error){
    if(generation!==analyticsGeneration)return;
    analyticsError=error.name==='TypeError'?'No se pudo conectar. Comprueba la API y el origen permitido (CORS).':error.message;
    if(!alertsOnly){analyticsResult=null;analyticsAlerts=[];analyticsIncidents=[];}
  } finally {
    if(generation===analyticsGeneration){analyticsBusy=false;route();}
  }
}
document.addEventListener('submit',async event=>{
  const id=event.target.id;
  if(!['analytics-filters','analytics-alert-filters'].includes(id))return;
  event.preventDefault();if(analyticsBusy)return;
  const values=Object.fromEntries(new FormData(event.target));
  if(id==='analytics-filters'){
    if(!analyticsSession)return;
    const end=values.to?new Date(values.to):new Date(),start=values.from?new Date(values.from):new Date(end.getTime()-values.days*86400000);
    if(start>=end||end-start>90*86400000||end>new Date()){analyticsError='Elige un rango pasado de hasta 90 días.';analyticsFeedback();return;}
    analyticsSession={...analyticsSession,...values};alertPage=0;
    history.replaceState(null,'',location.pathname+(values.origin==='simulado'?'?origen=simulado':'')+location.hash);
  }else{alertFilters=values;alertPage=0;}
  await loadAnalytics(false,id==='analytics-alert-filters');
});
document.addEventListener('click',async event=>{
  const button=event.target.closest('button');if(!button)return;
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
      document.getElementById('dialog-body').innerHTML=`<p>${escapeHtml(a.mensaje)}</p><dl><dt>Estado</dt><dd>${escapeHtml(a.estado)}</dd><dt>Variable</dt><dd>${escapeHtml(variableLabels[a.variable]||a.variable)}</dd><dt>Fecha estimada</dt><dd>${escapeHtml(new Date(a.fecha_estimada).toLocaleString())}</dd><dt>Probabilidad</dt><dd>${escapeHtml(probability(a))}</dd><dt>Rango</dt><dd>${a.limite_inferior.toFixed(2)}–${a.limite_superior.toFixed(2)} (orientativo, no calibrado)</dd><dt>Origen</dt><dd>${escapeHtml(a.origen)}</dd></dl>`;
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

function renderIncidentFeedback() {
  const target=document.getElementById('analytics-incidents-list');if(!target)return;
  const labels=[['fuga_confirmada','Fuga confirmada'],['uso_normal','Uso normal'],
    ['falla_sensor','Falla del sensor'],['falso_positivo','Falso aviso'],['indeterminado','Indeterminado']];
  target.innerHTML=analyticsIncidents.length?analyticsIncidents.map(item=>`<article class="saved-alert incident-card"><div><span class="pill">${escapeHtml(item.nivel)}</span> <span class="alert-state">${escapeHtml(item.estado)}</span><h3>${escapeHtml(item.mensaje)}</h3><p>${escapeHtml(new Date(item.creada_en).toLocaleString())} · ${item.punto_id?`Punto ${escapeHtml(item.punto_id)}`:'Sin punto asociado'}</p><small>Este reporte se guarda como evidencia posterior y no cambia la alerta original ni demuestra precisión del modelo.</small></div><form class="incident-feedback-form" data-incident-feedback="${escapeHtml(item.id)}"><label>Resultado observado<select name="etiqueta" required>${labels.map(([value,label])=>`<option value="${value}">${label}</option>`).join('')}</select></label><label>Nota de evidencia (opcional)<textarea name="nota" maxlength="500" rows="2"></textarea></label><button type="submit">Registrar resultado</button><span class="incident-feedback-status" role="status" aria-live="polite">${escapeHtml(incidentFeedbackMessages[item.id]||'')}</span></form></article>`).join(''):`<div class="analytics-empty"><h3>${analyticsSession?'Sin incidentes observados':'Conecta una instalación'}</h3><p>Los incidentes de operación aparecerán aquí para registrar su resultado.</p></div>`;
  if(typeof translateDashboardLocale==='function')translateDashboardLocale(document.body);
}

document.addEventListener('submit',async event=>{
  const form=event.target.closest('form[data-incident-feedback]');if(!form)return;
  event.preventDefault();if(analyticsBusy||!analyticsSession)return;
  const id=form.dataset.incidentFeedback,values=new FormData(form),nota=String(values.get('nota')||'').trim();
  analyticsBusy=true;analyticsError='';analyticsFeedback();
  try{
    const evidencia=nota?{nota}:{};
    await analyticsFetch(`incidents/${id}/feedback`,'POST',{etiqueta:values.get('etiqueta'),evidencia});
    incidentFeedbackMessages[id]='Resultado registrado. La alerta original permanece intacta.';
    await loadAnalytics(false,true);
  }catch(error){analyticsBusy=false;analyticsError=error.message;route();}
});
