import React, { useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { useDashboardData } from '../useDashboardData';
const { formatIncident, formatPredictiveRisk, formatSyncTime } = require('../presentation');

export default function AlertsScreen({ session }) {
  const [horizon, setHorizon] = useState(24);
  const { installations, installation, dashboard, loading, error, offline, load, selectInstallation } = useDashboardData(session, horizon);
  const risks = dashboard?.overview?.alertas || [];
  const incidents = (dashboard?.incidents || []).map(formatIncident);

  return (
    <ScrollView
      style={styles.wrapper}
      contentContainerStyle={styles.container}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={() => load(installation?.id)} tintColor="#0b3d91" />}
    >
      <Text style={styles.eyebrow}>YAKU INSIGHT · ALERTAS DE LA API</Text>
      <Text style={styles.title}>Alertas</Text>
      {installation ? <Text style={styles.subtitle}>{installation.nombre || 'Instalación'}</Text> : null}

      <View style={styles.horizonRow}>
        {[6, 12, 24].map((hours) => {
          const active = horizon === hours;
          return (
            <Pressable
              key={`horizon:${hours}`}
              accessibilityRole="button"
              accessibilityState={{ selected: active }}
              disabled={loading}
              style={[styles.horizonButton, active && styles.horizonButtonActive]}
              onPress={() => setHorizon(hours)}
            >
              <Text style={[styles.horizonText, active && styles.selectorTextActive]}>{hours} h</Text>
            </Pressable>
          );
        })}
      </View>

      {installations.length > 1 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.selector}>
          {installations.map((item) => {
            const active = String(item.id) === String(installation?.id);
            return (
              <Pressable
                key={`${item.organizacion_id}:${item.id}`}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
                accessibilityLabel={`${item.organizacion_nombre || 'Organización'}, ${item.nombre || 'Instalación'}${active ? ', seleccionada' : ''}`}
                disabled={loading}
                style={[styles.selectorButton, active && styles.selectorButtonActive]}
                onPress={() => selectInstallation(item.id)}
              >
                <Text style={[styles.selectorText, active && styles.selectorTextActive]}>
                  {item.nombre || `Instalación ${item.id}`}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      ) : null}

      {loading ? <View style={styles.notice}><ActivityIndicator color="#0b3d91" /><Text style={styles.noticeText}>Consultando alertas autorizadas…</Text></View> : null}
      {error ? (
        <View accessibilityRole="alert" style={styles.errorBox}>
          <Text style={styles.errorTitle}>No se pudieron consultar las alertas</Text>
          <Text style={styles.errorText}>{error}</Text>
          <Text style={styles.errorText}>La pantalla no muestra el contenido de una sesión anterior como si estuviera actualizado.</Text>
          <Pressable style={styles.retryButton} onPress={() => load(installation?.id)} accessibilityRole="button">
            <Text style={styles.retryText}>Reintentar</Text>
          </Pressable>
        </View>
      ) : null}

      {!loading && !error && !installation ? (
        <View style={styles.emptyCard}>
          <Text style={styles.cardTitle}>Sin sedes disponibles</Text>
          <Text style={styles.description}>Las alertas aparecerán cuando tengas acceso a una instalación con información.</Text>
        </View>
      ) : null}

      {!loading && !error && dashboard ? (
        <>
          <Text style={styles.syncText}>{formatSyncTime(dashboard.fetchedAt, offline)}</Text>
          {offline ? <Text accessibilityRole="alert" style={styles.offlineNotice}>
            Sin conexión. Los riesgos e incidentes guardados pueden estar desactualizados; no representan el estado actual.
          </Text> : null}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>{offline ? 'Riesgos de la última sincronización' : 'Riesgos calculados ahora'}</Text>
            <Text style={styles.sectionNote}>
              La probabilidad de estos riesgos no está disponible: el motor aún no está calibrado con datos de campo.
            </Text>
            {risks.length ? risks.map((risk) => {
              const item = formatPredictiveRisk(risk);
              return (
                <View key={item.id} style={styles.card}>
                  <View style={styles.row}>
                    <Text style={styles.cardTitle}>{item.title}</Text>
                    <Text style={styles.badge}>{item.severity}</Text>
                  </View>
                  {item.probability ? <Text style={styles.description}>{item.probability}</Text> : null}
                  {item.horizon ? <Text style={styles.description}>Ventana: {item.horizon} h</Text> : null}
                </View>
              );
            }) : (
              <Text style={styles.description}>{offline
                ? 'La última sincronización no informó riesgos estimados.'
                : 'El análisis actual no informó riesgos estimados.'}</Text>
            )}
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Incidentes operativos registrados</Text>
            <Text style={styles.sectionNote}>
              {offline
                ? 'Eventos guardados por el proceso de analítica en la última sincronización.'
                : 'Estos eventos fueron guardados por el proceso de analítica. Se muestran aparte de los riesgos calculados ahora.'}
            </Text>
            {incidents.length ? incidents.map((incident) => (
              <View style={styles.card} key={`incident:${incident.id}`}>
                <View style={styles.row}>
                  <Text style={styles.cardTitle}>{incident.title}</Text>
                  <Text style={styles.badge}>{incident.severity}</Text>
                </View>
                <Text style={styles.description}>
                  {incident.state} · {incident.type}{incident.origin ? ` · ${incident.origin}` : ''}
                </Text>
              </View>
            )) : (
              <View style={styles.emptyCard}>
                <Text style={styles.description}>No hay incidentes registrados para esta instalación.</Text>
              </View>
            )}
          </View>
        </>
      ) : null}

      <Pressable style={styles.refreshButton} onPress={() => load(installation?.id)} disabled={loading} accessibilityRole="button">
        <Text style={styles.refreshText}>{loading ? 'Actualizando…' : 'Actualizar alertas'}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#f4f9ff' },
  container: { padding: 20, paddingBottom: 36 },
  eyebrow: { color: '#0b3d91', fontSize: 12, fontWeight: '700', letterSpacing: 1 },
  title: { fontSize: 28, fontWeight: '800', color: '#0f172a', marginTop: 8 },
  subtitle: { color: '#475569', marginTop: 4, marginBottom: 14 },
  selector: { marginVertical: 10, maxHeight: 48 },
  selectorButton: { paddingHorizontal: 14, paddingVertical: 10, marginRight: 8, backgroundColor: '#ffffff', borderRadius: 20, borderWidth: 1, borderColor: '#dbe5f2' },
  selectorButtonActive: { backgroundColor: '#0b3d91', borderColor: '#0b3d91' },
  selectorText: { color: '#334155', fontWeight: '600' },
  selectorTextActive: { color: '#ffffff' },
  horizonRow: { flexDirection: 'row', gap: 8, marginVertical: 10 },
  horizonButton: { minWidth: 54, alignItems: 'center', paddingHorizontal: 14, paddingVertical: 9, borderRadius: 18, borderWidth: 1, borderColor: '#dbe5f2', backgroundColor: '#ffffff' },
  horizonButtonActive: { backgroundColor: '#0b3d91', borderColor: '#0b3d91' },
  horizonText: { color: '#334155', fontWeight: '700' },
  syncText: { color: '#64748b', fontSize: 12, marginTop: 8 },
  offlineNotice: { color: '#7c2d12', backgroundColor: '#ffedd5', padding: 12, borderRadius: 10, fontSize: 13, marginTop: 8 },
  section: { marginTop: 21 },
  sectionTitle: { fontSize: 18, color: '#0f172a', fontWeight: '700', marginBottom: 7 },
  sectionNote: { color: '#64748b', fontSize: 12, marginBottom: 11, lineHeight: 18 },
  card: { backgroundColor: '#ffffff', padding: 15, borderRadius: 14, marginBottom: 10 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 },
  cardTitle: { flex: 1, fontSize: 15, fontWeight: '700', color: '#0f172a' },
  badge: { color: '#92400e', fontSize: 11, fontWeight: '700' },
  description: { color: '#475569', fontSize: 12, marginTop: 8, lineHeight: 18 },
  notice: { alignItems: 'center', backgroundColor: '#ffffff', padding: 18, borderRadius: 12, marginTop: 14 },
  noticeText: { color: '#475569', marginTop: 8 },
  errorBox: { backgroundColor: '#fff1f2', padding: 15, borderRadius: 12, marginTop: 14 },
  errorTitle: { color: '#9f1239', fontWeight: '700' },
  errorText: { color: '#881337', marginTop: 6 },
  retryButton: { alignSelf: 'flex-start', backgroundColor: '#9f1239', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 10, marginTop: 12 },
  retryText: { color: '#ffffff', fontWeight: '700' },
  emptyCard: { backgroundColor: '#ffffff', padding: 15, borderRadius: 14, marginVertical: 6 },
  refreshButton: { backgroundColor: '#0b3d91', borderRadius: 12, padding: 14, alignItems: 'center', marginTop: 18 },
  refreshText: { color: '#ffffff', fontWeight: '700' },
});
