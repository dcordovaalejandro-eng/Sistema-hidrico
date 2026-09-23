import React from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { demoAlerts } from '../config';

export default function AlertsScreen() {
  return (
    <ScrollView style={styles.wrapper} contentContainerStyle={styles.container}>
      <Text style={styles.title}>Alertas predictivas</Text>
      {demoAlerts.map((alert) => (
        <View key={alert.id} style={styles.card}>
          <View style={styles.row}>
            <Text style={styles.titleText}>{alert.title}</Text>
            <Text style={[styles.badge, alert.severity === 'alta' ? styles.badgeHigh : alert.severity === 'media' ? styles.badgeMedium : styles.badgeLow]}>{alert.status}</Text>
          </View>
          <Text style={styles.description}>{alert.description}</Text>
          <Text style={styles.time}>{alert.time}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#f8fbff' },
  container: { padding: 20, paddingBottom: 32 },
  title: { fontSize: 28, fontWeight: '800', color: '#0f172a', marginBottom: 14 },
  card: {
    backgroundColor: '#ffffff',
    padding: 16,
    borderRadius: 14,
    marginBottom: 12,
    shadowColor: '#0b3d91',
    shadowOpacity: 0.04,
    shadowRadius: 8,
    elevation: 2,
  },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  titleText: { fontSize: 18, fontWeight: '700', color: '#0f172a' },
  badge: { fontSize: 11, paddingHorizontal: 8, paddingVertical: 4, borderRadius: 999, overflow: 'hidden', fontWeight: '700' },
  badgeHigh: { backgroundColor: '#fee2e2', color: '#b91c1c' },
  badgeMedium: { backgroundColor: '#fef3c7', color: '#92400e' },
  badgeLow: { backgroundColor: '#dcfce7', color: '#166534' },
  description: { color: '#475569', marginTop: 8 },
  time: { marginTop: 10, color: '#64748b', fontSize: 12 },
});
