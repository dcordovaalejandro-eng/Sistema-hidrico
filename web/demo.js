'use strict';
const metrics = [['Consumo hoy', '612 L', '6% menos que ayer'], ['Reservorio', '72%', 'Nivel dentro del rango'], ['Caudal actual', '17,2 L/min', 'Lectura simulada'], ['Alertas', '2', 'Ambas preventivas']];
document.getElementById('metrics').innerHTML = metrics.map(([label, value, note]) => `<article class="metric"><span>${label}</span><strong>${value}</strong><small>${note}</small></article>`).join('');

const values = [12, 9, 7, 8, 10, 18, 31, 45, 38, 29, 22, 20, 18, 17, 19, 23, 35, 48, 42, 33, 26, 21, 17, 14];
const width = 720, height = 210, pad = 12, max = Math.max(...values);
const points = values.map((value, index) => `${pad + index * (width - pad * 2) / (values.length - 1)},${height - pad - value * (height - pad * 2) / max}`).join(' ');
document.getElementById('consumption-chart').innerHTML = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><path class="grid-line" d="M${pad} 55H${width - pad}M${pad} 105H${width - pad}M${pad} 155H${width - pad}"/><polygon class="area" points="${pad},${height - pad} ${points} ${width - pad},${height - pad}"/><polyline class="line" points="${points}"/></svg>`;

const periods = [['Madrugada', 92], ['Mañana', 215], ['Tarde', 168], ['Noche', 173]], barMax = Math.max(...periods.map(row => row[1]));
document.getElementById('forecast-bars').innerHTML = periods.map(([label, value]) => `<div><strong>${value} L</strong><i style="height:${Math.round(value / barMax * 105)}px"></i><span>${label}</span></div>`).join('');
