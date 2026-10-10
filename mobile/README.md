# Yaku Insight Mobile

Aplicación React Native/Expo del usuario HidroSense. Android constituye la plataforma objetivo de esta versión piloto.

## Funciones implementadas en el cliente

- Inicio de sesión mediante `POST /api/v1/auth/android/login`.
- Sesión Android almacenada en `expo-secure-store`, disponible sólo con el dispositivo desbloqueado; el refresh token se renueva y rota cuando un endpoint devuelve `401`. Los JWT antiguos guardados por la versión anterior en AsyncStorage se eliminan y no se restauran.
- Consulta de las organizaciones e instalaciones que la API autoriza al usuario.
- Selector de casa/sede compartido conceptualmente por Resumen y Alertas, con identidad de organización visible.
- Resumen desde `/api/v1/analytics/overview` y `/api/v1/organizaciones/{organizacion_id}/instalaciones/{instalacion_id}/resumen?origen=real`.
- El pronostico de consumo permite elegir 6/12/24 horas. Muestra historia observada y serie futura con colores separados, corte de datos, hora objetivo local y banda orientativa no calibrada; el grafico es desplazable y los puntos tienen etiquetas accesibles.
- Alertas actuales de analítica y el historial de incidentes operativos se consultan por separado. La interfaz identifica los índices heurísticos y las bandas no calibradas.
- Las métricas representan mediciones que recibieron calidad válida. El cliente no sustituye datos ausentes por fixtures de demostración.
- Sincronización manual, carga, error, historia insuficiente, sede vacía y estados de sesión vencida.
- Logout solicita revocación del servidor y siempre borra la sesión protegida del dispositivo, incluso sin red.
- Vinculación inicia en una instalación ya autorizada; la cámara se abre sólo después de pulsar el botón y conceder permiso. Sólo acepta JSON QR versionado (`schema_version`, `uid`, `codigo_activacion`) con el contrato de `POST /api/v1/organizaciones/{org}/instalaciones/{site}/vinculaciones`. El secreto permanece en memoria durante el intento, no se guarda en SecureStore/AsyncStorage ni se incluye en mensajes de UI.

Las pruebas locales de presentación comprueban que lecturas nulas, sensores defectuosos e historias vacías no generen valores ficticios y que las bandas e índices mantengan sus etiquetas de incertidumbre.

## API y red

No hay dirección de API productiva incluida en el repositorio. Configura `EXPO_PUBLIC_API_BASE_URL` en el entorno que arranca Expo para apuntar a una dirección alcanzable desde el dispositivo:

- Emulador Android en la máquina de desarrollo: `http://10.0.2.2:8000` es el valor local de desarrollo predeterminado.
- Simulador iOS: el valor local usa `http://127.0.0.1:8000`.
- Teléfono real: configura la IP local alcanzable o, preferiblemente fuera del desarrollo aislado, un dominio HTTPS. No supongas que `127.0.0.1` del teléfono corresponde al ordenador.

Puedes tomar `mobile/.env.example` como plantilla para el entorno local. No pongas tokens, contraseñas ni direcciones de bases de datos en Expo; las variables `EXPO_PUBLIC_*` terminan visibles en el bundle. No publiques builds con HTTP sin TLS.

Para que la app funcione en un dispositivo real, configura la base de datos, esquema `001-009`, JWT y los orígenes CORS de backend mediante su configuración de desarrollo; nunca apuntes los tests o el simulador a las credenciales privadas de producción.

## Desarrollo y verificación local

Con Node.js instalado y las dependencias de este directorio:

```powershell
npm install
npm test
npm run start
```

Exportar el bundle Android sin instalar ni modificar una instalación remota:

```powershell
npx expo export --platform android
```

Para compilar un APK release local despues de generar el proyecto nativo con `npx expo prebuild --platform android --no-install`:

```powershell
cd android
.\gradlew.bat assembleRelease
```

El APK autocontenido verificado esta en `dist/yaku-insight-pilot.apk`. Usa certificado de desarrollo; no distribuir como release de tienda. Requiere aceptacion final en Android 11+ con URL de API de prueba alcanzable. Expo Go no certifica este APK.

## Límites pendientes

- Permisos globales y sedes domésticas siguen limitados al modelo de API realmente expuesto. El cliente respeta su autorización actual; no reemplaza la migración de roles.
- Sin dispositivo Android y API configurada no se puede afirmar aceptación física ni sincronización real.
- Las pruebas de JavaScript de presentación no certifican comportamiento nativo, TLS de producción, seguridad integral o mediciones de campo.

## Cache offline

- Resumen compacto aislado por usuario, organizacion y sede, cifrado con expo-secure-store y limitado a 24 horas. Solo se usa ante perdida de red; conserva lecturas, alertas e incidentes recientes y puntos de pronostico 6/12/24 h. El aviso muestra la ultima sincronizacion y declara la vista de solo lectura. Se borra al cerrar sesion o cambiar de cuenta.
