# BOM provisional — HidroSense Basic v0.1

Los precios son sólo referencias internacionales observadas el 2026-10-06; no
incluyen envío, importación, IGV, mecanizado ni instalación en Perú. No comprar
cantidades múltiples antes de validar una unidad en bancada.

## Electrónica principal

| Cant. | Componente propuesto | Función | Estado |
|---:|---|---|---|
| 1 | ESP32-S3-DevKitC-1 N8R8 o equivalente oficial | Control, Wi-Fi y diagnóstico USB | Recomendado |
| 1 | ADS1115 genuino o módulo de proveedor trazable | ADC externo de 16 bits/4 canales | Recomendado |
| 1 | DS3231 con batería adecuada | Hora durante desconexión | Recomendado |
| 1 | Módulo microSD 3.3 V de calidad | Cola offline | Recomendado |
| 1 | microSD industrial 4–16 GB | Retención local | Recomendado |
| 1 | Transceptor RS-485 aislado 3.3 V | Turbidez Modbus | Recomendado |
| 1 | Entrada optoaislada o aislador digital | Pulso del caudalímetro | Recomendado |
| 1 | TVS, fusible rearmable/portafusible, protección de polaridad | Protección de entrada | Obligatorio |
| 1 | Convertidor buck 12 V a 5 V, ≥2 A, de proveedor trazable | Alimentación de lógica/sensores | Obligatorio |
| 1 | Regulador 3.3 V separado si la placa elegida lo requiere | Dominio analógico/digital | Por diseño |
| 3 | Divisores 0.1 % y filtros RC | Protección/escala analógica | Obligatorio |

## Sensores de la unidad de campo

| Variable | Componente propuesto | Datos relevantes | Observación |
|---|---|---|---|
| Nivel | DFRobot A02YYUW / SEN0311 | UART, 3–450 cm, zona ciega 3 cm, IP67 | Montaje superior sin contacto |
| Caudal | DFRobot SEN0217 para bancada | 1–30 L/min, 450 pulsos/L, ±5 % indicado | Sólo si la tubería piloto es 1/2”; validar material/certificación |
| Presión | DFRobot SEN0257 | 0–1.6 MPa, salida 0.5–4.5 V, rosca G1/4 | Puede sobrar rango para uso doméstico; validar presión real |
| pH | DFRobot SEN0169-V2 | 0–14 pH, ±0.1 pH a 25 °C, calibración a dos puntos | Añadir soluciones pH 4/7 y mantenimiento de electrodo |
| Turbidez | DFRobot SEN0710 | 0–1000 NTU, RS-485, IP68, resolución 0.1 NTU | Opción de campo; costo aproximado publicado USD 229 |
| Temperatura auxiliar | DS18B20 encapsulado o PT100 con interfaz apropiada | Compensación y diagnóstico | Requiere ampliar contrato si se publica |

Fuentes técnicas oficiales:

- [ESP32-S3 — descripción y capacidades](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/product-overview.html)
- [A02YYUW — ficha oficial](https://www.dfrobot.com/product-1935.html)
- [SEN0217 — ficha oficial](https://wiki.dfrobot.com/sen0217)
- [SEN0257 — ficha oficial](https://wiki.dfrobot.com/sen0257/)
- [SEN0169 — ficha oficial](https://www.dfrobot.com/product-2069.html/)
- [SEN0710 — ficha oficial](https://www.dfrobot.com/product-3104.html)
- [ADS1115 — ficha oficial de Texas Instruments](https://www.ti.com/product/ADS1115)

## Mecánica, hidráulica y gabinete

| Cant. | Elemento | Requisito mínimo |
|---:|---|---|
| 1 | Gabinete policarbonato | IP65/IP66, placa de montaje y tapa adecuada para Wi-Fi |
| 1 juego | Prensaestopas | IP68, diámetros correspondientes a cada cable |
| 1 | Fuente externa | 12 V DC, Clase II/aislada; corriente definida tras cerrar actuadores |
| 1 | Desconexión local | Interruptor/fusible accesible y etiquetado |
| 1 juego | Borneras y férulas | Sin empalmes flotantes ni cables estañados bajo tornillo |
| según sitio | Adaptadores, tees y válvulas de aislamiento | Compatibles con diámetro, presión y material de la instalación |
| según sitio | Cámara/bypass de pH y turbidez | Extraíble, sin bolsas de aire y con acceso para limpieza |
| 1 | Soporte de nivel | Rígido, perpendicular al agua y fuera del chorro de entrada |

## Herramientas y patrones de calibración

- multímetro confiable;
- fuente de laboratorio con límite de corriente;
- recipiente graduado o balanza para calibrar caudal;
- manómetro de referencia para presión;
- soluciones buffer pH 4.00 y 7.00 vigentes;
- patrón de turbidez recomendado por el fabricante;
- termómetro de referencia;
- protección ocular, guantes y elementos de bloqueo hidráulico/eléctrico.

## Presupuesto de orden de magnitud

Para una unidad de campo con turbidez industrial, gabinete, protecciones y piezas
hidráulicas, reservar **USD 450–700** antes de envío/importación. Una bancada con
turbidez relativa económica puede costar menos, pero no sirve para afirmar NTU ni
para cumplir por completo el contrato del piloto.

## No comprar todavía

- electroválvula, hasta conocer diámetro, presión, caudal requerido y tensión;
- bomba, hasta calcular altura dinámica, caudal y protección eléctrica;
- caudalímetro definitivo, hasta medir la tubería real;
- fuente definitiva, hasta cerrar la suma de cargas;
- gabinete perforado, hasta congelar conectores y disposición interna.

