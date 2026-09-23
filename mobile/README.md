# Yaku Insight Mobile

Aplicación móvil inicial para la versión Android del proyecto, siguiendo la propuesta de React Native + JavaScript del hito 14.

## Estado

Es una base funcional de pantalla de login y dashboard con flujo de sesión local, lista para conectarse a la API FastAPI del backend cuando se defina la configuración del servidor.

## Ejecutar

```bash
cd mobile
npm install
npm start
```

Luego elegir Android o web desde Expo.

## Flujo

- Login con email y contraseña
- Persistencia local de sesión en AsyncStorage
- Dashboard con indicadores de nivel, consumo y alertas
- Pantalla de alertas con clasificación de riesgo
- Salida segura de sesión

## Siguiente paso

Conectar la app con `POST /api/v1/auth/android/login` y consultar la instalación autorizada con el access token.
