"""Prototipo virtual HidroSense con panel 3D en http://127.0.0.1:8100

Reemplaza al equipo físico ESP32 en la presentación. Simula un tanque elevado
de 5000 L con bomba y 5 sensores (caudal, nivel, presión, pH y turbidez) y
envía telemetría al API local con el mismo contrato que el hardware
(POST /api/v1/iot/mensajes). Desde la página se ve el prototipo en 3D y se
pueden modificar los datos: valores manuales, fallas de sensor, fugas, bomba,
corte de red, intervalo de envío, etc.

Uso:  python local/prototipo_virtual.py [--puerto 8100] [--intervalo 2]
"""
import argparse
import json
import math
import random
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))

import uvicorn  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import BaseModel, ConfigDict, Field  # noqa: E402

DEVICE_UID = 'YAKU-VIRTUAL-001'
DEVICE_CREDENTIAL = 'local-prototipo-virtual-solo-en-esta-laptop'
ENDPOINT = 'http://127.0.0.1:8000/api/v1/iot/mensajes'
PAGE = Path(__file__).resolve().parent / 'prototipo_web' / 'index.html'
# El totalizador sobrevive a reinicios del prototipo: el servidor calcula el consumo
# por diferencias, así un reinicio a mitad de hora no deja la hora incompleta.
COUNTER_FILE = Path(__file__).resolve().parent / 'logs' / 'totalizador.json'
COUNTER_EPOCH = 1

TANK_L, TANK_CM = 5000, 100           # 50 L por cm
# La bomba arranca en 66 cm: en operación normal el nivel no cruza el mínimo
# de alerta del dashboard (62 cm); solo un corte, una fuga o un pico lo bajan.
PUMP_ON_CM, PUMP_OFF_CM, PUMP_LMIN = 66, 92, 45
START_CM = 78
MAX_QUEUE = 5000
QUALITY_TAU_MIN = 3.0                 # la calidad del agua cambia gradualmente (minutos físicos)
BASE_PH, BASE_NTU = 7.1, 1.1
# Umbrales de alerta: los mismos que la configuración de la instalación demo (seed_demo.py).
THRESHOLDS = {'nivel_min_cm': 62, 'presion_min_kpa': 240, 'ph_min': 6.5, 'ph_max': 8.5,
              'turbidez_max_ntu': 5}
# canal: (magnitud, mínimo y máximo calibrados en el servidor)
SENSORS = {
    'caudal': ('caudal_lmin', 0, 100),
    'nivel': ('nivel_cm', 0, 100),
    'presion': ('presion_kpa', 0, 1000),
    'ph': ('ph', 0, 14),
    'turbidez': ('turbidez_ntu', 0, 1000),
}


def default_controls():
    return {
        'bomba': 'auto', 'suministro': True, 'fuga_lmin': 0.0, 'demanda': 1.0,
        'turbidez_extra': 0.0, 'ph_offset': 0.0,
        'sensores': {canal: {'modo': 'auto', 'valor': None} for canal in SENSORS},
    }


class Device:
    """Física del tanque + cola de telemetría con confirmación (ACK) del servidor."""

    def __init__(self, endpoint, interval, accel):
        self.endpoint = endpoint
        self.lock = threading.Lock()
        self.rng = random.Random()
        self.level = float(START_CM)
        self.pump = False
        self.dry_protect = False
        self.counter_l = self.load_counter()
        self.counter_saved = time.monotonic()
        self.quality = {'ph': BASE_PH, 'turbidez': BASE_NTU}
        self.truth = {}
        self.inflow = self.outflow = 0.0
        self.controls = default_controls()
        self.paused = False
        self.offline = False          # WiFi caído: el ESP32 guarda los mensajes en memoria
        self.overflow = 0.0           # L/min que rebosan por la tapa del tanque
        self.interval = interval
        self.accel = accel
        self.boot_id = str(uuid.uuid4())
        self.sequence = 0
        self.queue = deque()
        self.sent = self.rejected = 0
        self.last = None
        self.last_readings = []
        self.next_send = time.monotonic()
        self.log = deque(maxlen=40)
        self.send_now = threading.Event()
        self.stop = threading.Event()
        self.physics(0)

    # ---------- totalizador ----------
    @staticmethod
    def load_counter():
        try:
            return float(json.loads(COUNTER_FILE.read_text(encoding='utf-8'))['litros'])
        except (OSError, ValueError, KeyError, TypeError):
            return 0.0

    def save_counter(self, force=False):
        if force or time.monotonic() - self.counter_saved > 10:
            try:
                COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
                COUNTER_FILE.write_text(json.dumps({'litros': round(self.counter_l, 3)}), encoding='utf-8')
            except OSError:
                pass
            self.counter_saved = time.monotonic()

    # ---------- física ----------
    def physics(self, seconds):
        c = self.controls
        now = datetime.now(timezone.utc)
        hour = (now - timedelta(hours=5)).hour + now.minute / 60          # hora de Lima
        demand = max(0.0, (17 + 2 * math.sin(2 * math.pi * (hour - 7) / 24)) * c['demanda'])
        wanted_out = demand + c['fuga_lmin']
        # Protección contra marcha en seco: en automático la bomba no arranca
        # (o se detiene) si la red pública no tiene agua.
        self.dry_protect = c['bomba'] == 'auto' and not c['suministro']
        if self.dry_protect:
            self.pump = False
        elif c['bomba'] == 'auto':
            if self.level <= PUMP_ON_CM:
                self.pump = True
            elif self.level >= PUMP_OFF_CM:
                self.pump = False
        else:
            self.pump = c['bomba'] == 'on'
        if self.level >= TANK_CM:
            self.pump = self.pump and c['bomba'] == 'on'
        self.inflow = PUMP_LMIN if (self.pump and c['suministro']) else 0.0
        minutes = seconds / 60
        if minutes > 0:
            available = self.level * TANK_L / TANK_CM + self.inflow * minutes
            out_l = min(wanted_out * minutes, available)
            self.outflow = out_l / minutes
            litres = self.level * TANK_L / TANK_CM + self.inflow * minutes - out_l
            excess = max(0.0, litres - TANK_L)
            self.overflow = excess / minutes
            self.level = min(TANK_CM, max(0.0, litres * TANK_CM / TANK_L))
        else:
            self.outflow = wanted_out if self.level > 0 else 0.0
        targets = {'ph': min(14.0, max(0.0, BASE_PH + c['ph_offset'])),
                   'turbidez': max(0.0, BASE_NTU + c['turbidez_extra'])}
        k = 1 - math.exp(-minutes / QUALITY_TAU_MIN) if minutes > 0 else 0.0
        for key, target in targets.items():
            self.quality[key] += (target - self.quality[key]) * k
        self.truth = {
            'caudal': self.outflow,
            'nivel': self.level,
            'presion': self.pressure(),
            'ph': self.quality['ph'],
            'turbidez': self.quality['turbidez'],
        }
        self.targets = targets

    def pressure(self):
        # Columna de agua de la torre + nivel del tanque, menos pérdidas por
        # fricción (crecen con el caudal) y por la fuga. Con el tanque casi
        # vacío entra aire y la presión cae a cero.
        head = 200 + 0.95 * self.level
        losses = 0.02 * self.outflow ** 2 + 1.6 * self.controls['fuga_lmin']
        drained = min(1.0, self.level / 5.0)
        return max(0.0, (head - losses) * drained)

    def compose(self):
        noise = {'caudal': .3, 'nivel': .15, 'presion': 1.0, 'ph': .04, 'turbidez': .07}
        readings = []
        for canal, (magnitude, lo, hi) in SENSORS.items():
            ctl = self.controls['sensores'][canal]
            if ctl['modo'] == 'falla':
                readings.append({'canal': canal, 'magnitud': magnitude, 'valor': None, 'calidad': 'sin_dato',
                                 'error_codigo': 'SENSOR_SIN_RESPUESTA', 'contador_epoch': None})
                continue
            if ctl['modo'] == 'manual' and ctl['valor'] is not None:
                value = ctl['valor']
            else:
                value = self.truth[canal] + self.rng.gauss(0, noise[canal])
            readings.append({'canal': canal, 'magnitud': magnitude,
                             'valor': round(min(hi, max(lo, value)), 3), 'calidad': 'valida',
                             'error_codigo': None, 'contador_epoch': None})
        readings.append({'canal': 'totalizador', 'magnitud': 'contador_l', 'valor': round(self.counter_l, 3),
                         'calidad': 'valida', 'error_codigo': None, 'contador_epoch': COUNTER_EPOCH})
        return readings

    # ---------- envío ----------
    def enqueue(self):
        now = datetime.now(timezone.utc)
        readings = self.compose()
        message = {
            'schema_version': 1, 'uid': DEVICE_UID, 'boot_id': self.boot_id,
            'secuencia': str(self.sequence), 'tipo': 'telemetria',
            'capturado_en': now.isoformat(timespec='milliseconds').replace('+00:00', 'Z'),
            'reloj_valido': True, 'origen': 'simulado', 'lecturas': readings,
        }
        self.sequence += 1
        if len(self.queue) >= MAX_QUEUE:
            self.queue.popleft()
        self.queue.append(message)
        self.last_readings = readings

    def post(self, message):
        request = urllib.request.Request(
            self.endpoint, data=json.dumps(message).encode(), method='POST',
            headers={'Authorization': 'Bearer ' + DEVICE_CREDENTIAL, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read(16384) or b'{}')
        except urllib.error.HTTPError as error:
            try:
                body = json.loads(error.read(16384) or b'{}')
            except ValueError:
                body = {}
            return error.code, body
        except (OSError, ValueError):
            return None, {}

    def flush(self):
        if self.offline:
            if self.queue:
                message = self.queue[-1]
                with self.lock:
                    self.last = {'hora': datetime.now().strftime('%H:%M:%S'), 'secuencia': message['secuencia'],
                                 'lecturas': {r['canal']: r['valor'] for r in message['lecturas']},
                                 'estado': 'en_cola', 'detalle': f'Sin WiFi: {len(self.queue)} en memoria'}
                    if not self.log or self.log[0].get('estado') != 'en_cola':
                        self.log.appendleft(self.last)
                    else:
                        self.log[0] = self.last
            return
        while self.queue:
            message = self.queue[0]
            status, body = self.post(message)
            entry = {'hora': datetime.now().strftime('%H:%M:%S'), 'secuencia': message['secuencia'],
                     'lecturas': {r['canal']: r['valor'] for r in message['lecturas']}}
            if status in (200, 201) and body.get('secuencia') == message['secuencia'] \
                    and body.get('estado') in ('persistido', 'duplicado'):
                self.queue.popleft()
                with self.lock:
                    self.sent += 1
                    self.last = {**entry, 'estado': 'ok', 'detalle': f"mensaje {body.get('mensaje_id')}"}
                    self.log.appendleft(self.last)
            elif status is not None and 400 <= status < 500:
                # El servidor validó y rechazó el mensaje: descartarlo para no bloquear la cola.
                self.queue.popleft()
                with self.lock:
                    self.rejected += 1
                    self.last = {**entry, 'estado': 'rechazado',
                                 'detalle': f"{status} {body.get('codigo', '')}".strip()}
                    self.log.appendleft(self.last)
            else:
                with self.lock:
                    self.last = {**entry, 'estado': 'en_cola', 'detalle': 'API sin respuesta'}
                    if not self.log or self.log[0].get('estado') != 'en_cola':
                        self.log.appendleft(self.last)
                break

    def run(self):
        previous = time.monotonic()
        while not self.stop.is_set():
            now = time.monotonic()
            with self.lock:
                self.physics((now - previous) * self.accel)
                # El totalizador avanza en tiempo REAL (sin la aceleración de la física):
                # así el consumo horario que deriva el servidor es realista.
                self.counter_l += self.outflow * (now - previous) / 60
                self.save_counter()
                due = (not self.paused and now >= self.next_send) or self.send_now.is_set()
                if due:
                    self.send_now.clear()
                    self.next_send = now + self.interval
                    self.enqueue()
            previous = now
            if due or self.queue:
                self.flush()
            self.stop.wait(0.25)

    # ---------- API ----------
    def snapshot(self):
        with self.lock:
            return {
                'dispositivo': DEVICE_UID, 'endpoint': self.endpoint,
                'fisica': {'nivel_cm': self.level, 'caudal_lmin': self.outflow, 'entrada_lmin': self.inflow,
                           'bomba': self.pump, 'proteccion_seco': self.dry_protect,
                           'totalizador_l': self.counter_l, 'rebose_lmin': self.overflow,
                           'objetivo': self.targets,
                           **{k: v for k, v in self.truth.items() if k in ('presion', 'ph', 'turbidez')}},
                'umbrales': THRESHOLDS,
                'bomba_rango_cm': [PUMP_ON_CM, PUMP_OFF_CM],
                'controles': {**self.controls, 'pausado': self.paused, 'sin_wifi': self.offline,
                              'intervalo': self.interval,
                              'acelerar': self.accel},
                'lecturas': self.last_readings,
                'envio': {'enviados': self.sent, 'rechazados': self.rejected, 'en_cola': len(self.queue),
                          'ultimo': self.last, 'secuencia': self.sequence,
                          'proximo_en': None if self.paused else max(0.0, self.next_send - time.monotonic())},
                'registro': list(self.log),
            }


class SensorControl(BaseModel):
    model_config = ConfigDict(extra='forbid')
    modo: Literal['auto', 'manual', 'falla']
    valor: float | None = Field(default=None, ge=0, le=1000, allow_inf_nan=False)


class Control(BaseModel):
    model_config = ConfigDict(extra='forbid')
    bomba: Literal['auto', 'on', 'off'] | None = None
    suministro: bool | None = None
    fuga_lmin: float | None = Field(default=None, ge=0, le=60)
    demanda: float | None = Field(default=None, ge=0, le=3)
    turbidez_extra: float | None = Field(default=None, ge=0, le=200)
    ph_offset: float | None = Field(default=None, ge=-5, le=5)
    pausado: bool | None = None
    intervalo: float | None = Field(default=None, ge=1, le=120)
    acelerar: float | None = Field(default=None, ge=1, le=300)
    nivel_fisico: float | None = Field(default=None, ge=0, le=100)
    sin_wifi: bool | None = None
    sensores: dict[Literal['caudal', 'nivel', 'presion', 'ph', 'turbidez'], SensorControl] | None = None


def create_app(device: Device) -> FastAPI:
    app = FastAPI(title='Prototipo virtual HidroSense', docs_url=None, redoc_url=None)

    @app.get('/')
    def page():
        return FileResponse(PAGE, headers={'Cache-Control': 'no-store'})

    @app.get('/api/estado')
    def state():
        return device.snapshot()

    @app.post('/api/control')
    def control(body: Control):
        with device.lock:
            data = body.model_dump(exclude_none=True)
            for key in ('bomba', 'suministro', 'fuga_lmin', 'demanda', 'turbidez_extra', 'ph_offset'):
                if key in data:
                    device.controls[key] = data[key]
            if 'pausado' in data:
                device.paused = data['pausado']
                device.next_send = time.monotonic() + (0 if not data['pausado'] else device.interval)
            if 'intervalo' in data:
                device.interval = data['intervalo']
                device.next_send = min(device.next_send, time.monotonic() + device.interval)
            if 'acelerar' in data:
                device.accel = data['acelerar']
            if 'nivel_fisico' in data:
                device.level = data['nivel_fisico']
            if 'sin_wifi' in data:
                device.offline = data['sin_wifi']
            for canal, ctl in data.get('sensores', {}).items():
                device.controls['sensores'][canal] = ctl
            device.physics(0)
        # Un cambio en lo que miden los sensores se transmite de inmediato,
        # así el dashboard lo refleja sin esperar al siguiente intervalo.
        if data.keys() - {'pausado', 'intervalo', 'acelerar', 'sin_wifi'} and not device.paused:
            device.send_now.set()
        return device.snapshot()

    @app.post('/api/enviar')
    def send_now():
        device.send_now.set()
        return {'ok': True}

    @app.post('/api/reiniciar')
    def reset():
        with device.lock:
            device.controls = default_controls()
            device.paused = False
            device.offline = False
            device.level = float(START_CM)
            device.quality = {'ph': BASE_PH, 'turbidez': BASE_NTU}
            device.physics(0)
        device.send_now.set()
        return device.snapshot()

    return app


def main():
    parser = argparse.ArgumentParser(description='Prototipo virtual HidroSense')
    parser.add_argument('--puerto', type=int, default=8100)
    parser.add_argument('--intervalo', type=float, default=2, help='segundos entre envíos')
    parser.add_argument('--acelerar', type=float, default=20,
                        help='aceleración de la física del tanque (las horas de captura son reales)')
    parser.add_argument('--endpoint', default=ENDPOINT)
    args = parser.parse_args()
    device = Device(args.endpoint, args.intervalo, args.acelerar)
    worker = threading.Thread(target=device.run, daemon=True)
    worker.start()
    print(f'Prototipo virtual {DEVICE_UID}: panel en http://127.0.0.1:{args.puerto} -> {args.endpoint}')
    try:
        uvicorn.run(create_app(device), host='127.0.0.1', port=args.puerto, log_level='warning')
    finally:
        device.stop.set()
        device.save_counter(force=True)


if __name__ == '__main__':
    main()
