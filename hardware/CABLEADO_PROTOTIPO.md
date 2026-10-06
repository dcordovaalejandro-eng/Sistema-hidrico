# Cableado y alimentación — HidroSense v0.1

Este documento es una especificación preliminar de banco. La asignación final de
GPIO se congela después de confirmar la variante exacta del ESP32-S3-DevKitC-1 y
revisar su esquemático.

## Dominios eléctricos

```text
12 VDC protegido
├── sensor turbidez RS-485 (10–30 V)
├── reserva para actuadores (fusible separado, desconectada en Basic)
└── buck 5 V
    ├── ESP32-S3 por entrada 5 V/USB sólo durante banco
    ├── sensor de presión
    ├── acondicionador pH
    ├── sensor de nivel
    └── caudalímetro

3.3 V de lógica
├── ADS1115
├── RTC
├── microSD compatible
└── lado lógico de interfaces aisladas
```

La tierra analógica se conduce en estrella hacia el acondicionamiento. Motores,
válvulas y relés no retornan corriente por el mismo conductor fino de los sensores.

## Mapa lógico provisional

| Señal | Interfaz ESP32-S3 | GPIO provisional | Protección/interfaz |
|---|---|---:|---|
| I2C SDA | I²C | 8 | 3.3 V; pull-up único calculado |
| I2C SCL | I²C | 9 | 3.3 V; pull-up único calculado |
| microSD CS | SPI | 10 | módulo realmente compatible con 3.3 V |
| microSD MOSI | SPI | 11 | serie 22–33 Ω si el trazado lo exige |
| microSD SCK | SPI | 12 | serie 22–33 Ω si el trazado lo exige |
| microSD MISO | SPI | 13 | 3.3 V |
| nivel TX→ESP RX | UART | 17 | confirmar nivel lógico del módulo usado |
| nivel RX/control | UART/GPIO | 18 | no dejar flotante |
| pulso de caudal | contador/IRQ | 4 | optoaislado o level shifter 5→3.3 V |
| RS-485 RX/TX | UART | 15/16 | transceptor aislado, terminación según bus |
| RS-485 DE/RE | GPIO | 7 | estado seguro en arranque |
| válvula | salida reservada | sin asignar | driver aislado; deshabilitada en Basic |
| bomba | salida reservada | sin asignar | contactor/driver seguro; deshabilitada |

No usar GPIO de strapping o JTAG sin revisar el arranque de la placa exacta.

## Entradas ADS1115

| Canal | Señal | Tratamiento |
|---|---|---|
| A0 | presión 0.5–4.5 V | divisor de precisión para máximo ≤3.0 V, RC y clamp |
| A1 | pH | divisor/protección según tensión medida del acondicionador, RC |
| A2 | reserva analógica | entrada protegida; a GND si no se usa |
| A3 | diagnóstico de alimentación | divisor para supervisar 5 V o 12 V |

El software reconstruirá la tensión original con los valores reales medidos de
resistencias. La calibración física se almacena versionada; no se copiarán
coeficientes nominales como si fueran calibración de campo.

## Caudal

El SEN0217 puede producir niveles cercanos a 5 V. No conectarlo directamente al
ESP32. La entrada debe soportar al menos 225 pulsos/s para 30 L/min usando la
constante publicada de 450 pulsos/L. El firmware cuenta pulsos por hardware y
calcula:

```text
litros_intervalo = pulsos_intervalo / pulsos_por_litro_calibrado
caudal_lmin = litros_intervalo * 60 / segundos_intervalo
```

`pulsos_por_litro_calibrado` se determina con volumen de referencia; 450 es sólo
el punto de partida.

## Nivel y volumen

El sensor se instala en la tapa, perpendicular a una superficie tranquila. Se
registran:

- distancia sensor–fondo;
- zona muerta superior;
- altura útil;
- geometría del reservorio;
- compensación/filtrado;
- distancia medida al agua.

Para un tanque de sección constante:

```text
nivel_cm = altura_interior_cm - distancia_agua_cm
porcentaje = 100 * nivel_cm / altura_util_cm
volumen_l = capacidad_l * nivel_cm / altura_util_cm
```

Tanques irregulares requieren tabla de aforo; no se aproximarán linealmente sin
documentarlo.

## RS-485

- Par trenzado A/B y tierra de referencia según interfaz.
- Terminación de 120 Ω sólo en extremos de un bus largo; no añadirla ciegamente.
- Protección contra transientes y aislamiento para cable exterior.
- El SEN0710 usa Modbus-RTU y alimentación de 10–30 V.
- Un fallo o timeout produce `calidad=sin_dato`, no cero NTU.

## Gabinete

- Separar físicamente baja tensión, entradas analógicas y salidas de potencia.
- Antena Wi-Fi lejos de metal, fuente, relés y cables de motor.
- Bucle de goteo antes de cada entrada de cable.
- Respiradero hidrofóbico si hay ciclos térmicos/condensación.
- Etiquetas para serial, fusibles, tensión y conectores.

