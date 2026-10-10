import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';

import { fetchAccessibleInstallations, linkHidroSense } from '../api';
const { parseDeviceActivationQr } = require('../deviceActivationQr');

export default function LinkDeviceScreen({ session }) {
  const [permission, requestPermission] = useCameraPermissions();
  const [installations, setInstallations] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const scanHandled = useRef(false);
  const selected = installations.find((item) => String(item.id) === String(selectedId)) || null;

  const loadInstallations = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const rows = await fetchAccessibleInstallations(session);
      setInstallations(rows);
      setSelectedId((current) => rows.some((row) => String(row.id) === String(current))
        ? current : (rows[0]?.id ?? null));
    } catch (cause) {
      setError(cause?.message || 'No se pudieron consultar tus instalaciones autorizadas.');
    } finally {
      setLoading(false);
    }
  }, [session]);

  useEffect(() => { loadInstallations(); }, [loadInstallations]);

  const startScan = async () => {
    setError('');
    setMessage('');
    if (!selected) {
      setError('Primero necesitas una instalación que puedas administrar.');
      return;
    }
    try {
      let currentPermission = permission;
      if (!currentPermission?.granted) currentPermission = await requestPermission();
      if (!currentPermission?.granted) {
        setError('Se requiere permiso de cámara para leer el QR. Puedes habilitarlo en los ajustes del dispositivo.');
        return;
      }
    } catch {
      setError('No se pudo solicitar permiso de cámara. Revisa los ajustes del dispositivo.');
      return;
    }
    scanHandled.current = false;
    setScanning(true);
  };

  const handleBarcode = async ({ type, data }) => {
    if (type !== 'qr' || scanHandled.current || submitting) return;
    scanHandled.current = true;
    setScanning(false);
    setSubmitting(true);
    setError('');
    setMessage('');
    let activation;
    try {
      activation = parseDeviceActivationQr(data);
      await linkHidroSense(session, selected, activation);
      setMessage('HidroSense vinculado a la instalación seleccionada.');
      await loadInstallations();
    } catch (cause) {
      setError(cause?.message || 'No se pudo vincular el equipo. Verifica el QR y vuelve a intentarlo.');
    } finally {
      if (activation) activation.codigo_activacion = '';
      activation = null;
      setSubmitting(false);
    }
  };

  if (scanning) {
    return (
      <View style={styles.cameraScreen}>
        <CameraView
          style={StyleSheet.absoluteFill}
          facing="back"
          barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
          onBarcodeScanned={handleBarcode}
        />
        <View style={styles.cameraOverlay}>
          <Text style={styles.cameraTitle}>Escanea el QR de activación</Text>
          <Text style={styles.cameraHelp}>El código se enviará una vez a la API y no se guardará en el teléfono.</Text>
          <View style={styles.scanFrame} />
          <Pressable style={styles.cancelButton} onPress={() => setScanning(false)} accessibilityRole="button">
            <Text style={styles.cancelText}>Cancelar</Text>
          </Pressable>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={styles.wrapper} contentContainerStyle={styles.container}>
      <Text style={styles.eyebrow}>YAKU INSIGHT · EQUIPOS</Text>
      <Text style={styles.title}>Vincular HidroSense</Text>
      <Text style={styles.subtitle}>Selecciona una instalación autorizada y escanea el QR de activación del equipo.</Text>

      {installations.length > 0 ? (
        <View accessibilityRole="radiogroup" accessibilityLabel="Instalación de destino" style={styles.installationList}>
          {installations.map((item) => {
            const active = String(item.id) === String(selectedId);
            return (
              <Pressable key={`${item.organizacion_id}:${item.id}`} accessibilityRole="radio"
                accessibilityState={{ checked: active }} disabled={loading || submitting}
                style={[styles.installationOption, active && styles.installationOptionActive]}
                onPress={() => setSelectedId(item.id)}>
                <Text style={[styles.installationName, active && styles.installationNameActive]}>
                  {item.nombre || `Instalación ${item.id}`}
                </Text>
                <Text style={[styles.organizationName, active && styles.installationNameActive]}>
                  {item.organizacion_nombre || 'Organización autorizada'}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ) : null}

      {loading ? <View style={styles.notice}><ActivityIndicator color="#0b3d91" /><Text style={styles.noticeText}>Consultando instalaciones autorizadas…</Text></View> : null}
      {!loading && installations.length === 0 && !error ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyTitle}>No hay instalaciones disponibles</Text>
          <Text style={styles.bodyText}>Necesitas acceso de administración a una instalación para vincular un equipo.</Text>
        </View>
      ) : null}
      {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text></View> : null}
      {message ? <View accessibilityRole="status" style={styles.successBox}><Text style={styles.successText}>{message}</Text></View> : null}

      <Pressable style={[styles.primaryButton, (!selected || loading || submitting) && styles.disabledButton]}
        onPress={startScan} disabled={!selected || loading || submitting} accessibilityRole="button">
        <Text style={styles.primaryText}>{submitting ? 'Vinculando…' : 'Escanear código QR'}</Text>
      </Pressable>
      <Pressable style={styles.secondaryButton} onPress={loadInstallations} disabled={loading || submitting} accessibilityRole="button">
        <Text style={styles.secondaryText}>Actualizar instalaciones</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#f4f9ff' },
  container: { padding: 20, paddingTop: 52, paddingBottom: 40 },
  eyebrow: { color: '#0b3d91', fontSize: 12, fontWeight: '700', letterSpacing: 1 },
  title: { fontSize: 28, fontWeight: '800', color: '#0f172a', marginTop: 8 },
  subtitle: { color: '#475569', marginTop: 8, marginBottom: 18, lineHeight: 21 },
  installationList: { gap: 10, marginBottom: 16 },
  installationOption: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#dbe5f2', borderRadius: 14, padding: 14 },
  installationOptionActive: { backgroundColor: '#0b3d91', borderColor: '#0b3d91' },
  installationName: { color: '#0f172a', fontWeight: '700', fontSize: 15 },
  organizationName: { color: '#64748b', marginTop: 4, fontSize: 12 },
  installationNameActive: { color: '#fff' },
  primaryButton: { backgroundColor: '#0b3d91', borderRadius: 12, padding: 15, alignItems: 'center', marginTop: 14 },
  disabledButton: { opacity: 0.5 },
  primaryText: { color: '#fff', fontWeight: '700' },
  secondaryButton: { padding: 14, alignItems: 'center', marginTop: 4 },
  secondaryText: { color: '#0b3d91', fontWeight: '700' },
  notice: { backgroundColor: '#fff', borderRadius: 12, padding: 18, alignItems: 'center', marginVertical: 12 },
  noticeText: { color: '#475569', marginTop: 8 },
  emptyCard: { backgroundColor: '#fff', borderRadius: 14, padding: 18 },
  emptyTitle: { color: '#0f172a', fontWeight: '700', fontSize: 16 },
  bodyText: { color: '#475569', lineHeight: 20, marginTop: 8 },
  errorBox: { backgroundColor: '#fff1f2', borderWidth: 1, borderColor: '#fecdd3', borderRadius: 12, padding: 14, marginVertical: 8 },
  errorText: { color: '#881337', lineHeight: 20 },
  successBox: { backgroundColor: '#f0fdf4', borderWidth: 1, borderColor: '#bbf7d0', borderRadius: 12, padding: 14, marginVertical: 8 },
  successText: { color: '#166534', lineHeight: 20 },
  cameraScreen: { flex: 1, backgroundColor: '#000' },
  cameraOverlay: { ...StyleSheet.absoluteFillObject, alignItems: 'center', justifyContent: 'space-between', paddingTop: 64, paddingBottom: 36, paddingHorizontal: 24 },
  cameraTitle: { color: '#fff', fontSize: 22, fontWeight: '800', textAlign: 'center' },
  cameraHelp: { color: '#fff', textAlign: 'center', marginTop: 12, lineHeight: 20 },
  scanFrame: { width: 260, height: 260, borderWidth: 3, borderColor: '#fff', borderRadius: 24, backgroundColor: 'transparent' },
  cancelButton: { backgroundColor: '#fff', borderRadius: 12, paddingHorizontal: 28, paddingVertical: 13 },
  cancelText: { color: '#0f172a', fontWeight: '700' },
});
