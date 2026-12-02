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
bomba automática (se enciende bajo 66 cm, se apaga en 92 cm; así la operación
normal no dispara alertas de nivel ni de presión) y 5 sensores:
caudal, nivel, presión, pH y turbidez, más el **totalizador** del caudalímetro
(litros acumulados). Cada 2 s envía un mensaje con el mismo
contrato que usaría el hardware (`POST /api/v1/iot/mensajes`, serial
`YAKU-VIRTUAL-001`).

Lógica de la simulación: la bomba tiene **protección contra marcha en seco**
(en automático no arranca si la red pública no tiene agua) y la **calidad del
agua cambia gradualmente** (pH y turbidez tienden a su nuevo valor en unos
minutos físicos, como en una mezcla real), en vez de saltar de golpe.

Su página muestra el prototipo en **3D** (torre, tanque con el nivel de agua,
bomba, tuberías con flujo animado, caudalímetro, manómetro, sonda de calidad y
el ESP32 con LED y cables que se iluminan en cada envío). Arrastra para girar,
rueda para acercar. No usa librerías externas: el motor 3D está en la propia
página y funciona sin Internet.

Sobre la escena, un **banner de estado** resume las alertas activas con los
mismos umbrales del dashboard; las etiquetas 3D y las tarjetas de cada sensor se
pintan en ámbar (alerta) o rojo (crítico), y cada sensor tiene una
**minigráfica** de sus últimos envíos con la línea del umbral. En el tanque se
marcan el mínimo de alerta (línea ámbar) y la banda de trabajo de la bomba.

Desde el panel puedes modificar lo que se envía:

- **Transmisión:** pausar/reanudar, enviar ahora, intervalo y velocidad de la física.
- **Cada sensor:** *Auto* (valor simulado), *Manual* (eliges el valor) o
  *Falla* (envía `sin_dato` con código de error).
- **Tanque y red:** bomba auto/encendida/apagada, corte de red, nivel del
  tanque, demanda, fuga, turbidez extra y desvío de pH.
- **Escenarios rápidos** (13, por categoría). *Calidad y pérdidas:* fuga, agua
  turbia, pH ácido, pH alcalino. *Red, demanda y bomba:* corte de red, pico de
  demanda, edificio sin consumo, bomba averiada, bomba trabada (el tanque
  rebosa). *Sensores y comunicación:* falla del sensor de nivel, del caudalímetro
  o de la sonda de calidad, y **sin WiFi** (el ESP32 guarda los mensajes en
  memoria y los reenvía en orden al volver). Cada uno es un interruptor (se
  marca *ACTIVO*), se pueden combinar y *Volver a operación normal* los apaga
  todos. Además hay acciones inmediatas: vaciar y llenar el tanque. Todo cambio
  se transmite al instante, sin esperar el intervalo.
- **Cableado:** botón *Cables*. Cada sensor tiene su cable de color desde el
  ESP32, por la torre y una bandeja portacables (nivel amarillo, caudal azul,
  presión naranja, pH morado, turbidez marrón, relé de la bomba verde y
  alimentación rojo). En cada envío la lectura viaja por su cable; un sensor en
  falla parpadea en rojo. El panel *Conexiones del ESP32* lista cada cable con
  su pin y estado.
- **Enfoque por componente:** barra superior (tanque, sensor de nivel, ESP32,
  tablero, bomba, caudalímetro, manómetro, sonda, red pública, edificio), clic
  sobre la escena o sobre una etiqueta, o clic en un cable del panel. La cámara
  se acerca y aparece una ficha con descripción, datos en vivo y su conexión.
  *Vista general* o doble clic vuelve atrás.

Si el API no responde, los mensajes quedan "en cola" y se reenvían en orden;
si el API rechaza un mensaje (validación), se marca como *rechazado* en el
registro y no bloquea a los siguientes. Las horas de captura son siempre
reales; la "velocidad física" solo acelera el movimiento del tanque.

Se puede ejecutar solo, con el API encendido:
`backend\.venv\Scripts\python.exe local\prototipo_virtual.py --puerto 8100`

Dónde se ve en la web: panel **En vivo** del dashboard (se actualiza cada 2 s y
marca en ámbar los valores fuera de los umbrales: nivel < 62 cm, presión
< 240 kPa, pH fuera de 6,5–8,5, turbidez > 5 NTU). También en **Configuración →
Inventario → Dispositivos**. Las gráficas y predicciones
trabajan por horas completas, así que las lecturas en vivo aparecen en ellas al
cerrar cada hora y recargar.

## Qué datos hay

- Organización *Yaku Demo*, instalación *Edificio Central*, tanque de 5000 L.
- 10 días de historia horaria que terminan en la hora actual. Las últimas 24 h
  muestran un descenso de nivel y presión (alertas de nivel y presión bajos), y
  las últimas 3 h un pico de consumo (anomalía crítica).
- El consumo (L) de los 10 días es historia precargada (incluida la hora en
  curso al iniciar). Desde ahí, el servidor deriva el consumo de cada hora del
  **totalizador** que envía el prototipo, así *Consumo esperado* y *Patrones de
  consumo* nunca quedan en "historial insuficiente". El totalizador avanza en
  tiempo real (sin la aceleración de la física) y se guarda en
  `local/logs/totalizador.json` para sobrevivir a reinicios del prototipo.
- A 2 s por envío se acumulan ~11 000 mediciones por hora. La analítica acepta
  hasta 100 000 por consulta: con 14 días de historia, sobra para una
  presentación, pero tras ~8 h seguidas conviene reiniciar `iniciar.ps1` o subir
  el intervalo.

La base vive **en memoria**: cada inicio parte de cero y regenera los datos con
fechas recientes. Lo que cambies durante la presentación se pierde al cerrar.

## Requisitos (ya presentes en esta laptop)

- `backend/.venv` con las dependencias de `backend/requirements.txt`.
- Node 22 y `database/supabase/tests/node_modules` (`npm ci --prefix database/supabase/tests`).

`backend/.env` (Supabase) no se modifica: el script lo sobrescribe solo en la
sesión con variables de entorno locales.
