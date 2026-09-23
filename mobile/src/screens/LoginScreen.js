import React, { useState } from 'react';
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { demoSession } from '../config';
import { loginAndroid } from '../api';

export default function LoginScreen({ onLogin, onDemo }) {
  const [email, setEmail] = useState('usuario@demo.local');
  const [password, setPassword] = useState('Demo123456');
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    try {
      setLoading(true);
      const session = await loginAndroid({ email, password });
      onLogin(session);
    } catch (error) {
      Alert.alert('No se pudo iniciar sesión', error.message || 'Comprueba la API y las credenciales.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.wrapper}>
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.card}>
          <Text style={styles.eyebrow}>YAKU INSIGHT</Text>
          <Text style={styles.title}>Monitor de agua</Text>
          <Text style={styles.subtitle}>Inicia sesión para ver tu instalación y alertas.</Text>

          <TextInput
            style={styles.input}
            value={email}
            onChangeText={setEmail}
            placeholder="correo@dominio.com"
            keyboardType="email-address"
            autoCapitalize="none"
          />
          <TextInput
            style={styles.input}
            value={password}
            onChangeText={setPassword}
            placeholder="Contraseña"
            secureTextEntry
          />

          <Pressable style={styles.primaryButton} onPress={handleLogin} disabled={loading}>
            <Text style={styles.primaryText}>{loading ? 'Accediendo…' : 'Iniciar sesión'}</Text>
          </Pressable>

          <Pressable
            style={styles.secondaryButton}
            onPress={() => onDemo(demoSession)}
          >
            <Text style={styles.secondaryText}>Entrar en modo demo</Text>
          </Pressable>

          <Text style={styles.hint}>La API FastAPI usa el endpoint Android para la autenticación real.</Text>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  wrapper: { flex: 1, backgroundColor: '#eaf4ff' },
  container: {
    flexGrow: 1,
    justifyContent: 'center',
    padding: 24,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 20,
    padding: 24,
    shadowColor: '#0b3d91',
    shadowOpacity: 0.12,
    shadowRadius: 18,
    elevation: 5,
  },
  eyebrow: {
    color: '#0b3d91',
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1.2,
    marginBottom: 8,
  },
  title: {
    fontSize: 30,
    fontWeight: '800',
    color: '#0f172a',
    marginBottom: 8,
  },
  subtitle: {
    color: '#475569',
    marginBottom: 20,
    fontSize: 15,
  },
  input: {
    backgroundColor: '#f8fafc',
    borderWidth: 1,
    borderColor: '#dfeaf7',
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    marginBottom: 14,
    fontSize: 16,
  },
  primaryButton: {
    backgroundColor: '#0b3d91',
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    marginTop: 8,
  },
  primaryText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '700',
  },
  secondaryButton: {
    backgroundColor: '#ecfeff',
    paddingVertical: 12,
    borderRadius: 12,
    alignItems: 'center',
    marginTop: 12,
  },
  secondaryText: {
    color: '#0b3d91',
    fontSize: 15,
    fontWeight: '700',
  },
  hint: {
    marginTop: 16,
    color: '#64748b',
    fontSize: 12,
    textAlign: 'center',
  },
});
