import React, { useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { useDashboardData } from '../useDashboardData';
const { buildDashboardMetrics, formatMeasurementTime, formatPredictiveRisk, formatPredictiveTime, formatSyncTime } = require('../presentation');

function timeLabel(value, options) {
  const date = new Date(value);
  return Number.isFinite(date.getTime())
    ? new Intl.DateTimeFormat('es-PE', { ...options, timeZone: 'America/Lima' }).format(date)
    : '—';
}

function ForecastPoint({ point, kind, maxValue, unit }) {
  const hasBand = kind === 'forecast' && Number.isFinite(point.lower) && Number.isFinite(point.upper);
  const upper = hasBand ? point.upper : point.value;
  const lower = hasBand ? point.lower : point.value;
  const scale = Math.max(maxValue, 0.001);
  const height = 54;
  const bandHeight = Math.max(2, ((upper - lower) / scale) * height);
  const barHeight = Math.max(2, (point.value / scale) * height);
  const description = kind === 'forecast'
    ? `Pronóstico ${formatPredictiveTime(point.at)}: ${point.value} ${unit}, ${hasBand ? `banda orientativa entre ${point.lower} y ${point.upper} ${unit}, no calibrada` : 'banda no disponible'}.`
    : `Histórico observado ${formatPredictiveTime(point.at)}: ${point.value} ${unit}.`;
  return (
    <View
      key={`${kind}:${point.at}`}
      accessible
      accessibilityRole="image"
      accessibilityLabel={description}
      style={styles.chartPoint}
    >
      <View style={styles.chartPlot}>
        {hasBand ? (
          <View
            accessibilityElementsHidden
            importantForAccessibility="no-hide-descendants"
            style={[styles.chartBand, {
              bottom: Math.max(0, (lower / scale) * height),
              height: bandHeight,
            }]}
          />
        ) : null}
        <View
          accessibilityElementsHidden
          importantForAccessibility="no-hide-descendants"
          style={[styles.chartBar, {
            height: barHeight,
            backgroundColor: kind === 'forecast' ? '#c24170' : '#0b3d91',
          }]}
        />
      </View>
      <Text style={styles.chartDate}>{timeLabel(point.at, { day: '2-digit', month: 'short' })}</Text>
      <Text style={styles.chartTime}>{timeLabel(point.at, { hour: '2-digit', minute: '2-digit' })}</Text>
      <Text style={styles.chartValue}>{new Intl.NumberFormat('es-PE', { maximumFractionDigits: 1 }).format(point.value)}</Text>
    </View>
  );
}

function ForecastSeries({ metric }) {
  const history = metric.observedSeries || [];
  const forecast = metric.forecastSeries || [];
  if (!history.length && !forecast.length) return null;
  const maxValue = Math.max(0.001, ...history.map((point) => point.value), ...forecast.map((point) => point.upper ?? point.value));
  return (
    <View style={styles.forecastSeries}>
      <Text style={styles.seriesHeading}>Historia observada · azul ({history.length} puntos mostrados)</Text>
      {history.length ? (
        <ScrollView horizontal showsHorizontalScrollIndicator accessibilityLabel="Serie histórica observada">
          <View style={styles.chartRow}>
            {history.map((point) => <ForecastPoint key={point.at} point={point} kind="history" maxValue={maxValue} unit={metric.unit} />)}
          </View>
        </ScrollView>
      ) : <Text style={styles.metricDetail}>No hay puntos históricos para esta serie.</Text>}
      <Text style={styles.seriesHeading}>Pronóstico · rosa; banda orientativa · verde</Text>
      {forecast.length ? (
        <ScrollView horizontal showsHorizontalScrollIndicator accessibilityLabel={`Serie pronosticada a ${metric.horizon} horas`}>
          <View style={styles.chartRow}>
            {forecast.map((point) => <ForecastPoint key={point.at} point={point} kind="forecast" maxValue={maxValue} unit={metric.unit} />)}
          </View>
        </ScrollView>
      ) : <Text style={styles.metricDetail}>No hay puntos pronosticados disponibles.</Text>}
      <Text style={styles.chartScale}>Barras desde cero; los puntos horarios se pueden recorrer horizontalmente. No es una probabilidad calibrada.</Text>
    </View>
  );
}

function MetricCard({ metric }) {
  const hasBand = Array.isArray(metric.uncertainty) && metric.uncertainty.every((value) => value !== null);

  return (
    <View style={[styles.metricCard, metric.kind === 'forecast' && styles.forecastMetricCard]}>
      <Text style={styles.metricLabel}>{metric.label}</Text>
      <Text style={styles.metricValue}>
        {metric.value}{metric.unit ? ` ${metric.unit}` : ''}
      </Text>
      <Text style={styles.metricSource}>{metric.source}</Text>
      {hasBand ? (
        <Text style={styles.metricDetail}>
          Banda orientativa no calibrada: {metric.uncertainty[0]}–{metric.uncertainty[1]} {metric.unit}
        </Text>
      ) : null}
      {metric.model ? <Text style={styles.metricDetail}>Modelo: {metric.model}</Text> : null}
      {metric.evaluationMae !== null ? (
        <Text style={styles.metricDetail}>
          MAE {metric.evaluationMae} {metric.unit}; baseline {metric.baselineMae ?? '—'} {metric.unit}
        </Text>
      ) : null}
      {metric.promotionStatus ? (
        <Text style={styles.metricDetail}>
          {metric.promotionStatus} Mejora MAE candidata: {metric.candidateMaeImprovementPct ?? '—'}%; sesgo relativo: {metric.candidateRelativeBiasPct ?? '—'}%.
        </Text>
      ) : null}
      {metric.capturedAt ? <Text style={styles.metricDetail}>{formatMeasurementTime(metric.capturedAt)}</Text> : null}
      {metric.kind === 'forecast' && metric.dataCutoffAt ? (
        <Text style={styles.metricDetail}>Datos observados hasta: {formatPredictiveTime(metric.dataCutoffAt)}</Text>
      ) : null}
      {metric.kind === 'forecast' && metric.forecastAt ? (
        <Text style={styles.metricDetail}>Estimación a {metric.horizon} h: {formatPredictiveTime(metric.forecastAt)}</Text>
      ) : null}
      {metric.kind === 'forecast' ? <ForecastSeries metric={metric} /> : null}
    </View>
  );
}

function RiskCard({ risk }) {
  const formatted = formatPredictiveRisk(risk);

  return (
    <View key={formatted.id} style={styles.alertCard}>
      <View style={styles.alertHeader}>
        <Text style={styles.alertTitle}>{formatted.title}</Text>
        <Text style={styles.badge}>{formatted.severity}</Text>
      </View>
      {formatted.probability ? (
        <Text style={styles.alertDescription}>{formatted.probability}</Text>
      ) : null}
      {formatted.horizon ? (
        <Text style={styles.alertTime}>Horizonte de la estimación: {formatted.horizon} h</Text>
      ) : null}
    </View>
  );
}

export default function DashboardScreen({ session }) {
  const [horizon, setHorizon] = useState(24);
  const {
    installations,
    installation,
    dashboard,
    loading,
    error,
    offline,
    load,
    selectInstallation,
  } = useDashboardData(session, horizon);
  const metrics = buildDashboardMetrics(dashboard, horizon);
  const risks = dashboard?.overview?.alertas || [];

  return (
    <ScrollView
      style={styles.wrapper}
      contentContainerStyle={styles.container}
      refreshControl={(
        <RefreshControl refreshing={loading} onRefresh={() => load(installation?.id)} tintColor="#0b3d91" />
      )}
    >
      <Text style={styles.eyebrow}>YAKU INSIGHT · DATOS DE LA API</Text>
      <Text style={styles.title}>Resumen</Text>
      {installation ? (
        <>
          <Text style={styles.subtitle}>
            {installation.nombre || 'Instalación'} · {installation.organizacion_nombre || 'Organización'}
          </Text>
          {installations.length > 1 ? (
            <>
              <Text style={styles.selectorTitle}>Selecciona una casa o sede</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.selector}>
                {installations.map((item) => {
                  const active = String(item.id) === String(installation.id);
                  return (
                    <Pressable
                      key={`${item.organizacion_id}:${item.id}`}
                      accessibilityRole="button"
                      accessibilityState={{ selected: active }}
                      accessibilityLabel={`${item.organizacion_nombre || 'Organización'}, ${item.nombre || 'Instalación'}${active ? ', seleccionada' : ''}`}
                      style={[styles.selectorButton, active && styles.selectorButtonActive]}
                      disabled={loading}
                      onPress={() => selectInstallation(item.id)}
                    >
                      <Text style={[styles.selectorText, active && styles.selectorTextActive]}>
                        {item.nombre || `Instalación ${item.id}`}
                      </Text>
                    </Pressable>
                  );
                })}
              </ScrollView>
            </>
          ) : null}
          <Text style={styles.selectorTitle}>Horizonte de pronóstico</Text>
          <View style={styles.horizonRow}>
            {[6, 12, 24].map((hours) => {
              const active = horizon === hours;
              return (
                <Pressable
                  key={`horizon:${hours}`}
                  accessibilityRole="button"
                  accessibilityState={{ selected: active }}
                  accessibilityLabel={`Pronóstico a ${hours} horas${active ? ', seleccionado' : ''}`}
                  disabled={loading}
                  style={[styles.horizonButton, active && styles.horizonButtonActive]}
                  onPress={() => setHorizon(hours)}
                >
                  <Text style={[styles.horizonText, active && styles.selectorTextActive]}>{hours} h</Text>
                </Pressable>
              );
            })}
          </View>
        </>
      ) : (
        <Text style={styles.subtitle}>Consulta tus instalaciones y mediciones actuales.</Text>
      )}

      {loading ? (
        <View style={styles.notice}>
          <ActivityIndicator color="#0b3d91" />
          <Text style={styles.noticeText}>Consultando tus datos autorizados…</Text>
        </View>
      ) : null}

      {error ? (
        <View accessibilityRole="alert" style={styles.errorBox}>
          <Text style={styles.errorTitle}>No se pudieron actualizar los datos</Text>
          <Text style={styles.errorText}>{error}</Text>
          <Text style={styles.staleText}>Los datos de una consulta anterior no se presentan como actuales.</Text>
          <Pressable style={styles.retryButton} onPress={() => load(installation?.id)} accessibilityRole="button">
            <Text style={styles.retryText}>Reintentar</Text>
          </Pressable>
        </View>
      ) : null}

      {!loading && !error && installations.length === 0 ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyTitle}>Todavía no tienes una instalación vinculada</Text>
          <Text style={styles.emptyText}>
            Cuando agregues una casa o sede autorizada, aquí aparecerán sus lecturas y pronósticos reales.
          </Text>
        </View>
      ) : null}

      {!loading && !error && installation && dashboard ? (
        <>
          <Text style={styles.syncText}>{formatSyncTime(dashboard.fetchedAt, offline)}</Text>
          {offline ? <Text accessibilityRole="alert" style={styles.offlineNotice}>
            Sin conexión. Vista de solo lectura con datos guardados; no confirma el estado actual del equipo.
          </Text> : null}
          <View style={styles.metricsGrid}>
            {metrics.length ? metrics.map((metric, index) => (
              <MetricCard key={`${metric.label}:${metric.capturedAt || index}`} metric={metric} />
            )) : (
              <View style={styles.emptyCard}>
                <Text style={styles.emptyTitle}>Sin lecturas ni pronósticos disponibles</Text>
                <Text style={styles.emptyText}>
                  La instalación no tiene suficientes mediciones reales válidas para mostrar indicadores. No se rellenan los espacios con datos de demostración.
                </Text>
              </View>
            )}
          </View>

          {dashboard.overview?.estado === 'historial insuficiente' ? (
            <View style={styles.historyNotice}>
              <Text style={styles.historyTitle}>Aún se necesita más historia</Text>
              <Text style={styles.historyText}>
                Para calcular este pronóstico, el motor requiere al menos 73 horas válidas, completas y recientes de la serie correspondiente.
              </Text>
            </View>
          ) : null}

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>{offline ? 'Riesgos de la última sincronización' : 'Riesgos del análisis actual'}</Text>
            <Text style={styles.sectionNote}>
              Indicadores heurísticos sin calibración estadística; úsalos como aviso para revisar las mediciones.
            </Text>
            {risks.length ? risks.map((risk, index) => (
              <RiskCard key={`${risk.tipo_alerta}:${risk.punto_id}:${index}`} risk={risk} />
            )) : (
              <Text style={styles.emptyText}>{offline
                ? 'La última sincronización no informó riesgos estimados para esta instalación.'
                : 'El análisis actual no informó riesgos estimados para esta instalación.'}</Text>
            )}
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Alertas registradas</Text>
            {dashboard.incidents.length ? dashboard.incidents.slice(0, 3).map((incident) => (
              <View style={styles.alertCard} key={`incident:${incident.id}`}>
                <Text style={styles.alertTitle}>{incident.mensaje || 'Incidente operativo'}</Text>
                <Text style={styles.alertDescription}>
                  {incident.estado || 'Estado no disponible'} · {incident.tipo || 'Evento'}
                </Text>
              </View>
            )) : (
              <Text style={styles.emptyText}>No hay incidentes operativos guardados para esta instalación.</Text>
            )}
          </View>

          <Text style={styles.sessionText}>Cuenta: {session?.usuario?.email || 'sesión activa'}</Text>
        </>
      ) : null}

      <Pressable style={styles.refreshButton} onPress={() => load(installation?.id)} disabled={loading} accessibilityRole="button">
        <Text style={styles.refreshText}>{loading ? 'Actualizando…' : 'Actualizar ahora'}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#f4f9ff' },
  container: { padding: 20, paddingBottom: 40 },
  eyebrow: { color: '#0b3d91', fontSize: 12, fontWeight: '700', letterSpacing: 1 },
  title: { fontSize: 28, fontWeight: '800', color: '#0f172a', marginTop: 8 },
  subtitle: { color: '#475569', marginTop: 4, marginBottom: 18 },
  selectorTitle: { fontWeight: '700', color: '#334155', marginBottom: 8 },
  selector: { marginBottom: 14, maxHeight: 50 },
  selectorButton: { paddingHorizontal: 14, paddingVertical: 10, marginRight: 8, backgroundColor: '#ffffff', borderRadius: 20, borderWidth: 1, borderColor: '#dbe5f2' },
  selectorButtonActive: { backgroundColor: '#0b3d91', borderColor: '#0b3d91' },
  selectorText: { color: '#334155', fontWeight: '600' },
  selectorTextActive: { color: '#ffffff' },
  horizonRow: { flexDirection: 'row', gap: 8, marginBottom: 12 },
  horizonButton: { minWidth: 54, alignItems: 'center', paddingHorizontal: 14, paddingVertical: 9, borderRadius: 18, borderWidth: 1, borderColor: '#dbe5f2', backgroundColor: '#ffffff' },
  horizonButtonActive: { backgroundColor: '#0b3d91', borderColor: '#0b3d91' },
  horizonText: { color: '#334155', fontWeight: '700' },
  syncText: { color: '#64748b', fontSize: 12, marginBottom: 12 },
  offlineNotice: { color: '#7c2d12', backgroundColor: '#ffedd5', padding: 12, borderRadius: 10, fontSize: 13, marginBottom: 12 },
  metricsGrid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', gap: 10 },
  metricCard: { width: '48%', minHeight: 126, backgroundColor: '#ffffff', borderRadius: 16, padding: 14, marginBottom: 8, elevation: 2 },
  forecastMetricCard: { width: '100%', minHeight: 0 },
  metricLabel: { color: '#64748b', fontSize: 12, marginBottom: 8 },
  metricValue: { fontSize: 22, fontWeight: '800', color: '#0f172a' },
  metricSource: { color: '#15803d', fontSize: 11, fontWeight: '700', marginTop: 7 },
  metricDetail: { color: '#64748b', fontSize: 10, marginTop: 6 },
  forecastSeries: { marginTop: 14, borderTopWidth: 1, borderTopColor: '#e2e8f0', paddingTop: 10 },
  seriesHeading: { color: '#334155', fontSize: 11, fontWeight: '700', marginTop: 6, marginBottom: 6 },
  chartRow: { flexDirection: 'row', alignItems: 'flex-end', gap: 4, paddingVertical: 4 },
  chartPoint: { width: 43, alignItems: 'center', justifyContent: 'flex-end' },
  chartPlot: { width: 32, height: 62, alignItems: 'center', justifyContent: 'flex-end', position: 'relative', borderBottomWidth: 1, borderBottomColor: '#94a3b8' },
  chartBand: { position: 'absolute', width: 12, backgroundColor: '#86a987', opacity: 0.65, borderTopLeftRadius: 3, borderTopRightRadius: 3 },
  chartBar: { width: 5, borderTopLeftRadius: 3, borderTopRightRadius: 3 },
  chartDate: { color: '#475569', fontSize: 8, marginTop: 4 },
  chartTime: { color: '#64748b', fontSize: 8 },
  chartValue: { color: '#0f172a', fontSize: 9, fontWeight: '700', marginTop: 2 },
  chartScale: { color: '#64748b', fontSize: 9, lineHeight: 13, marginTop: 8 },
  section: { marginTop: 22 },
  sectionTitle: { fontSize: 19, fontWeight: '700', color: '#0f172a', marginBottom: 8 },
  sectionNote: { color: '#64748b', fontSize: 12, marginBottom: 10 },
  alertCard: { backgroundColor: '#ffffff', borderRadius: 14, padding: 15, marginBottom: 10 },
  alertHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 },
  alertTitle: { flex: 1, fontSize: 14, color: '#0f172a', fontWeight: '700' },
  badge: { fontSize: 11, color: '#92400e', fontWeight: '700' },
  alertDescription: { color: '#475569', marginTop: 7, fontSize: 12 },
  alertTime: { color: '#64748b', marginTop: 7, fontSize: 12 },
  historyNotice: { backgroundColor: '#fffbeb', borderColor: '#fde68a', borderWidth: 1, borderRadius: 12, padding: 14, marginTop: 12 },
  historyTitle: { color: '#92400e', fontWeight: '700' },
  historyText: { color: '#78350f', marginTop: 5, fontSize: 12 },
  notice: { backgroundColor: '#ffffff', padding: 18, borderRadius: 12, alignItems: 'center', marginVertical: 12 },
  noticeText: { color: '#475569', marginTop: 8 },
  errorBox: { backgroundColor: '#fff1f2', padding: 15, borderRadius: 12, borderWidth: 1, borderColor: '#fecdd3', marginVertical: 12 },
  errorTitle: { color: '#9f1239', fontWeight: '700' },
  errorText: { color: '#881337', marginTop: 5 },
  staleText: { color: '#881337', fontSize: 12, marginTop: 6 },
  retryButton: { alignSelf: 'flex-start', backgroundColor: '#9f1239', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 10, marginTop: 12 },
  retryText: { color: '#ffffff', fontWeight: '700' },
  emptyCard: { backgroundColor: '#ffffff', borderRadius: 14, padding: 18, marginTop: 10, marginBottom: 8 },
  emptyTitle: { color: '#0f172a', fontWeight: '700', fontSize: 16 },
  emptyText: { color: '#64748b', marginTop: 6, lineHeight: 19 },
  sessionText: { marginTop: 22, color: '#64748b', textAlign: 'center', fontSize: 12 },
  refreshButton: { backgroundColor: '#0b3d91', borderRadius: 12, padding: 14, alignItems: 'center', marginTop: 18 },
  refreshText: { color: '#ffffff', fontWeight: '700' },
});
