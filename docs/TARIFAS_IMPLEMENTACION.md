# Hito 18: estimación tarifaria

El motor separa pronóstico de volumen y cálculo monetario: **litros medidos declarados + litros futuros declarados → m³ → tarifa versionada → estimación**. No usa Machine Learning para predecir dinero ni genera recibos oficiales. No hay precios reales cargados en el repositorio; un responsable debe verificar y registrar la fuente antes de usar el catálogo.

## Reglas admitidas

Las tarifas se guardan en las tablas existentes `empresas_agua`, `tarifas` y `tarifa_tramos`. `empresa_id`, `categoria`, `vigente_desde` y `vigente_hasta` identifican cada versión; la fecha final es exclusiva. Cada tramo cobra **marginalmente** solo los m³ dentro de sus límites. El primer tramo debe empezar en cero, los siguientes deben ser contiguos y la tarifa debe cubrir todo el volumen solicitado. Se rechazan huecos, superposiciones, valores negativos/no finitos y ciclos que cruzan dos versiones: no se inventa prorrateo.

`reglas_json` debe declarar explícitamente el subconjunto soportado, incluso con importes cero:

```json
{"schema_version":1,"conceptos_fijos":[{"concepto":"Saneamiento","importe":"2.00"}],"impuesto_porcentaje":"0"}
```

El impuesto porcentual se aplica al consumo marginal más cargo fijo y conceptos fijos. Cada concepto/tramo se redondea a dos decimales con `ROUND_HALF_UP`; luego se suman y se redondea el impuesto. Si la tarifa real exige mínimos, subsidios, cargos volumétricos adicionales, impuestos selectivos o reglas de redondeo distintas, **esta versión no la reproduce**: sus claves no reconocidas causan rechazo. La moneda y URL de la fuente se conservan en el resultado.

## Cotización por contrato

`POST /api/v1/tarifas/contratos/estimacion` requiere Bearer token y rol administrador u operador del contrato. Usa el ciclo de `contratos_agua`, selecciona una sola versión que lo cubra completamente y persiste el desglose en `costos_estimados`, con origen `real` o `simulado` separado. Ejemplo de cuerpo —los valores son **declarados**, no verificados contra medidor ni modelo:

```json
{"contrato_id":1,"origen":"simulado","volumen_medido_l":"12000",
 "volumen_pronosticado_l":"3000","fuente_pronostico":"escenario_manual"}
```

El resultado identifica tarifa, empresa, categoría, vigencia, fuente URL, volumen, cargo fijo, tramos, conceptos, impuesto, total, ciclo y supuestos. Si no existe tarifa, hay versiones superpuestas, el ciclo queda parcialmente cubierto o los tramos/reglas no son compatibles, la API rechaza el cálculo. La ruta previa `POST /api/v1/tarifas/estimacion` continúa como calculadora manual con una tarifa enviada en el cuerpo; tampoco constituye una tarifa oficial.

La proyección futura de 6/12/24 horas del motor analítico **no se extrapola automáticamente** a todo un ciclo mensual. El solicitante debe aportar un volumen futuro y su fuente explícita; hasta conectar un pronóstico de ciclo validado, el campo se etiqueta como declarado. Los datos físicos y las tarifas oficiales aún requieren validación independiente. Las pruebas manuales reproducibles están en `backend/tests/test_tariffs.py`.
