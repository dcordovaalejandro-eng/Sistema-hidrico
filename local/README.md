# Presentación local (sin servicios externos)

Ejecuta toda la plataforma en esta laptop: base PostgreSQL embebida (PGlite),
API FastAPI y web en `http://127.0.0.1:8000`, y un **prototipo virtual** con
animación 3D que envía telemetría en vivo, en `http://127.0.0.1:8100`.
No usa Supabase, Railway, SMTP ni Internet.

## Iniciar

Desde la raíz del proyecto, en PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File local\iniciar.ps1
```

El script enciende la base, carga los datos de demostración, inicia el
prototipo virtual (puerto 8100) y el servidor (puerto 8000), y abre ambas
páginas en el navegador. `Ctrl+C` lo detiene todo.

Opciones: `-SinNavegador`, `-SinPrototipo`.

## Acceso

- Usuario: `admin`
- Contraseña: `admin`

`admin` funciona porque el script define `LOGIN_ALIAS_DOMAIN=example.com`: el
servidor completa un usuario sin `@` como `admin@example.com`. Fuera de este
script (producción) la variable está vacía y el login exige correo completo.

En el dashboard, elige el origen de datos **Simulado** y pulsa **Aplicar filtros**.

## Prototipo virtual: `http://127.0.0.1:8100`

Sustituye al equipo físico ESP32. Simula un tanque elevado de 5000 L con una
bomba automática (se enciende bajo 55 cm, se apaga en 90 cm) y 5 sensores:
caudal, nivel, presión, pH y turbidez. Cada 10 s envía un mensaje con el mismo
contrato que usaría el hardware (`POST /api/v1/iot/mensajes`, serial
`YAKU-VIRTUAL-001`).

Su página muestra el prototipo en **3D** (torre, tanque con el nivel de agua,
bomba, tuberías con flujo animado, caudalímetro, manómetro, sonda de calidad y
el ESP32 con LED y cables que se iluminan en cada envío). Arrastra para girar,
rueda para acercar. No usa librerías externas: el motor 3D está en la propia
página y funciona sin Internet.

Desde el panel puedes modificar lo que se envía:

- **Transmisión:** pausar/reanudar, enviar ahora, intervalo y velocidad de la física.
- **Cada sensor:** *Auto* (valor simulado), *Manual* (eliges el valor) o
  *Falla* (envía `sin_dato` con código de error).
- **Tanque y red:** bomba auto/encendida/apagada, corte de red, nivel del
  tanque, demanda, fuga, turbidez extra y desvío de pH.
- **Escenarios rápidos:** fuga, agua turbia, pH ácido, corte de red, falla del
  sensor de nivel, pico de demanda y vuelta a la normalidad.

Si el API no responde, los mensajes quedan "en cola" y se reenvían en orden;
si el API rechaza un mensaje (validación), se marca como *rechazado* en el
registro y no bloquea a los siguientes. Las horas de captura son siempre
reales; la "velocidad física" solo acelera el movimiento del tanque.

Se puede ejecutar solo, con el API encendido:
`backend\.venv\Scripts\python.exe local\prototipo_virtual.py --puerto 8100`

Dónde se ve en la web: **Configuración → Inventario → Dispositivos** (estado y
*Última comunicación* se actualizan en vivo). Las gráficas y predicciones
trabajan por horas completas, así que las lecturas en vivo aparecen en ellas al
cerrar cada hora y recargar.

## Qué datos hay

- Organización *Yaku Demo*, instalación *Edificio Central*, tanque de 5000 L.
- 10 días de historia horaria que terminan en la hora actual. Las últimas 24 h
  muestran un descenso de nivel y presión (alertas de nivel y presión bajos), y
  las últimas 3 h un pico de consumo (anomalía crítica).
- El consumo (L) es historia precargada; el prototipo virtual envía caudal,
  nivel, presión, pH y turbidez, no un totalizador de consumo.

La base vive **en memoria**: cada inicio parte de cero y regenera los datos con
fechas recientes. Lo que cambies durante la presentación se pierde al cerrar.

## Requisitos (ya presentes en esta laptop)

- `backend/.venv` con las dependencias de `backend/requirements.txt`.
- Node 22 y `database/supabase/tests/node_modules` (`npm ci --prefix database/supabase/tests`).

`backend/.env` (Supabase) no se modifica: el script lo sobrescribe solo en la
sesión con variables de entorno locales.
