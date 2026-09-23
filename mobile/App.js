import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNativeStackNavigator } from '@react-navigation/native-stack';

import { loadSession, clearSession, saveSession } from './src/storage';
import LoginScreen from './src/screens/LoginScreen';
import DashboardScreen from './src/screens/DashboardScreen';
import AlertsScreen from './src/screens/AlertsScreen';

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

function AuthenticatedTabs({ session, onLogout }) {
  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: false,
        tabBarStyle: styles.tabBar,
        tabBarActiveTintColor: '#0b3d91',
        tabBarInactiveTintColor: '#64748b',
      }}
    >
      <Tab.Screen name="Dashboard" options={{ title: 'Resumen' }}>
        {() => <DashboardScreen session={session} />}
      </Tab.Screen>
      <Tab.Screen name="Alerts" options={{ title: 'Alertas' }}>
        {() => <AlertsScreen session={session} />}
      </Tab.Screen>
      <Tab.Screen name="Profile" options={{ title: 'Perfil' }}>
        {() => (
          <View style={styles.profileScreen}>
            <Text style={styles.profileTitle}>Perfil</Text>
            <Text style={styles.profileText}>Usuario: {session?.usuario?.nombre}</Text>
            <Text style={styles.profileText}>Email: {session?.usuario?.email}</Text>
            <Pressable style={styles.demoButton} onPress={() => onLogout()}>
              <Text style={styles.demoText}>Usar datos demo</Text>
            </Pressable>
            <Pressable style={styles.logoutButton} onPress={onLogout}>
              <Text style={styles.logoutText}>Cerrar sesión</Text>
            </Pressable>
          </View>
        )}
      </Tab.Screen>
    </Tab.Navigator>
  );
}

function RootNavigator() {
  const [session, setSession] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const bootstrap = async () => {
      const savedSession = await loadSession();
      setSession(savedSession);
      setReady(true);
    };
    bootstrap();
  }, []);

  const handleLogin = async (nextSession) => {
    await saveSession(nextSession);
    setSession(nextSession);
  };

  const handleDemo = async (nextSession) => {
    await saveSession(nextSession);
    setSession(nextSession);
  };

  const handleLogout = async () => {
    await clearSession();
    setSession(null);
  };

  if (!ready) {
    return (
      <View style={styles.loadingScreen}>
        <ActivityIndicator size="large" color="#0b3d91" />
        <Text style={styles.loadingText}>Cargando sesión…</Text>
      </View>
    );
  }

  return (
    <NavigationContainer>
      <Stack.Navigator screenOptions={{ headerShown: false }}>
        {session ? (
          <Stack.Screen name="AppTabs">
            {() => <AuthenticatedTabs session={session} onLogout={handleLogout} />}
          </Stack.Screen>
        ) : (
          <Stack.Screen name="Login">
            {() => <LoginScreen onLogin={handleLogin} onDemo={handleDemo} />}
          </Stack.Screen>
        )}
      </Stack.Navigator>
    </NavigationContainer>
  );
}

export default function App() {
  return <RootNavigator />;
}

const styles = StyleSheet.create({
  tabBar: {
    backgroundColor: '#ffffff',
    borderTopColor: '#dfeaf7',
    height: 72,
    paddingBottom: 8,
  },
  loadingScreen: {
    flex: 1,
    backgroundColor: '#eef6ff',
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 12,
    color: '#0b3d91',
    fontWeight: '700',
  },
  profileScreen: {
    flex: 1,
    backgroundColor: '#f5faff',
    padding: 24,
    justifyContent: 'center',
  },
  profileTitle: {
    fontSize: 30,
    fontWeight: '800',
    color: '#0f172a',
    marginBottom: 16,
  },
  profileText: {
    fontSize: 16,
    color: '#334155',
    marginBottom: 8,
  },
  demoButton: {
    backgroundColor: '#dbeafe',
    borderRadius: 12,
    paddingVertical: 14,
    alignItems: 'center',
    marginTop: 18,
  },
  demoText: {
    color: '#0b3d91',
    fontWeight: '700',
    fontSize: 16,
  },
  logoutButton: {
    backgroundColor: '#0b3d91',
    borderRadius: 12,
    paddingVertical: 14,
    alignItems: 'center',
    marginTop: 12,
  },
  logoutText: {
    color: '#ffffff',
    fontWeight: '700',
    fontSize: 16,
  },
});
