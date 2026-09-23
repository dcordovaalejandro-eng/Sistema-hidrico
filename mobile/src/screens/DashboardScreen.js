import React, { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

const { loadDemoSnapshot, fallbackDemoMetrics, fallbackDemoAlerts } = require('../demoData');

export default function DashboardScreen({ session }) {
  const [metrics, setMetrics] = useState(fallbackDemoMetrics);
  const [alerts, setAlerts] = useState(fallbackDemoAlerts);
  const [sourceNotice, setSourceNotice] = useState('Cargando escenario web…');

  useEffect(() => {
    let active = true;

    const hydrate = async () => {
      const snapshot = await loadDemoSnapshot();
      if (!active) return;
      setMetrics(snapshot.metrics);
      setAlerts(snapshot.alerts);
      setSourceNotice(snapshot.notice);
    };

    hydrate();
    return () => {
      active = false;
    };
  }, []);

  return (
    <ScrollView style={styles.wrapper} contentContainerStyle={styles.container}>
      <Text style={styles.title}>Resumen</Text>
      <Text style={styles.subtitle}>Instalación: Reservorio Principal</Text>
      <Text style={styles.source}>{sourceNotice}</Text>

      <View style={styles.grid}>
        {metrics.map((metric) => (
          <View key={metric.label} style={styles.card}>
            <Text style={styles.metricLabel}>{metric.label}</Text>
            <Text style={styles.metricValue}>{metric.value} {metric.suffix}</Text>
            <Text style={styles.trend}>{metric.trend}</Text>
          </View>
        ))}
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Alertas recientes</Text>
        {alerts.map((alert) => (
          <View key={alert.id} style={styles.alertCard}>
            <View style={styles.alertHeader}>
              <Text style={styles.alertTitle}>{alert.title}</Text>
              <Text style={[styles.badge, alert.severity === 'alta' ? styles.badgeHigh : alert.severity === 'media' ? styles.badgeMedium : styles.badgeLow]}>{alert.status}</Text>
            </View>
            <Text style={styles.alertDescription}>{alert.description}</Text>
            <Text style={styles.alertTime}>{alert.time}</Text>
          </View>
        ))}
      </View>

      <Text style={styles.footer}>Sesión: {session?.usuario?.nombre || 'Demo'}</Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#f4f9ff' },
  container: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 28, fontWeight: '800', color: '#0f172a', marginTop: 8 },
  subtitle: { color: '#475569', marginTop: 4, marginBottom: 18 },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 12,
  },
  card: {
    width: '48%',
    backgroundColor: '#ffffff',
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    shadowColor: '#0b3d91',
    shadowOpacity: 0.05,
    shadowRadius: 10,
    elevation: 2,
  },
  metricLabel: { color: '#64748b', fontSize: 13, marginBottom: 8 },
  metricValue: { fontSize: 28, fontWeight: '800', color: '#0f172a' },
  trend: { color: '#10b981', marginTop: 8, fontWeight: '600' },
  section: { marginTop: 22 },
  sectionTitle: { fontSize: 20, fontWeight: '700', color: '#0f172a', marginBottom: 12 },
  alertCard: {
    backgroundColor: '#ffffff',
    borderRadius: 14,
    padding: 16,
    marginBottom: 12,
  },
  alertHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  alertTitle: { fontSize: 16, color: '#0f172a', fontWeight: '700' },
  badge: {
    fontSize: 11,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 999,
    overflow: 'hidden',
    fontWeight: '700',
  },
  badgeHigh: { backgroundColor: '#fee2e2', color: '#b91c1c' },
  badgeMedium: { backgroundColor: '#fef3c7', color: '#92400e' },
  badgeLow: { backgroundColor: '#dcfce7', color: '#166534' },
  alertDescription: { color: '#475569', marginTop: 8 },
  alertTime: { color: '#64748b', marginTop: 8, fontSize: 12 },
  footer: { marginTop: 22, color: '#64748b', textAlign: 'center' },
  source: { color: '#0b3d91', fontSize: 12, marginBottom: 10, fontWeight: '600' },
});
