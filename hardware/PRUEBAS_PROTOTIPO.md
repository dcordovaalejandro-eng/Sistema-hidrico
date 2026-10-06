# Plan de montaje y pruebas — HidroSense v0.1

Una etapa no puede omitirse por haber funcionado en simulación.

## 1. Inspección de recepción

- fotografiar embalaje, modelo, serial y estado;
- comprobar que tensión, rango, roscas y pinout coincidan con la compra;
- medir cortos entre alimentación y tierra antes de energizar;
- registrar certificados y hojas técnicas;
- poner en cuarentena cualquier componente distinto al pedido.

## 2. Alimentación

1. Probar la fuente sin carga.
2. Probar buck con carga electrónica y límite de corriente.
3. Verificar 12 V, 5 V y 3.3 V en tolerancia.
4. Simular inversión y sobrecorriente de forma controlada.
5. Medir reinicio del ESP32 al conectar/desconectar sensores.
6. Ensayar corte y retorno de energía sin corrupción de cola.

Cierre: 8 horas continuas sin reinicio inesperado ni calentamiento anormal.

## 3. Sensores individuales

### Nivel

- 10 distancias conocidas dentro del rango de uso;
- repetir con superficie quieta y perturbada;
- verificar zona ciega, condensación y blancos falsos;
- criterio inicial: error absoluto ≤2 cm en la geometría piloto.

### Caudal

- al menos cinco caudales y tres repeticiones;
- comparar contra volumen/masa y tiempo;
- obtener pulsos/L calibrados e incertidumbre;
- criterio inicial: error ≤5 % en el rango operativo declarado.

### Presión

- comparar cinco puntos ascendentes y descendentes con manómetro;
- detectar histéresis y cero fuera de rango;
- criterio inicial: error ≤2 % del rango operativo del piloto.

### pH

- calibrar con buffer 7 y 4 según fabricante;
- comprobar un tercer patrón o muestra de control;
- registrar temperatura y tiempo de estabilización;
- criterio inicial: error ≤0.2 pH durante el piloto.

### Turbidez

- limpiar óptica y eliminar burbujas;
- verificar cero y patrón conforme al fabricante;
- repetir después de ensuciar/limpiar controladamente;
- criterio inicial: error dentro de la ficha del sensor y repetibilidad registrada.

## 4. Cola y comunicaciones

- enviar cada 10 segundos durante 24 horas;
- cortar Wi-Fi 1 hora, 24 horas y luego el máximo de bancada disponible;
- reconectar y comprobar orden, deduplicación y timestamps;
- reiniciar durante escritura y verificar recuperación;
- retirar/llenar microSD y confirmar alerta técnica;
- verificar certificado inválido, credencial inválida y tópico ajeno.

Cierre: ninguna medición confirmada se duplica; ninguna pendiente se pierde en los
escenarios ensayados.

## 5. Integración hidráulica sin actuadores

- prueba de estanqueidad antes de energizar;
- 24 horas en bancada húmeda;
- 72 horas de adquisición continua;
- comparar mediciones manuales y digitales;
- inspeccionar condensación dentro del gabinete;
- etiquetar datos como reales de banco, no como validación de campo.

## 6. Observación en instalación real

- montaje autorizado y documentado;
- mínimo 7 días sólo lectura;
- medición manual diaria de contraste;
- registrar cortes de red/energía y mantenimiento;
- revisar falsas alertas antes de habilitar automatización.

## 7. Actuadores (fase posterior)

La electroválvula y bomba se ensayan primero con circuito de agua no crítico. Se
requieren parada local, estado seguro, expiración, confirmación física,
interbloqueos y pruebas de sensor averiado. Una identidad `simulado` nunca recibe
ACL para publicar comandos a un dispositivo real.

## Evidencia de cierre

- BOM y seriales reales;
- esquema eléctrico final;
- fotografías de montaje;
- versiones de firmware/backend;
- archivos de calibración;
- resultados crudos y resumen de errores;
- incidentes encontrados y correcciones;
- firma del responsable de instalación.

