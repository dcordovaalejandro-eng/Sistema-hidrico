# Vinculación del prototipo físico

## Experiencia del usuario

Crear la cuenta no requiere equipo. Después de verificar el correo e iniciar sesión, el usuario crea una organización e instalación (o acepta una invitación). Puede ir a **Infraestructura → Vincular dispositivo** ahora o más adelante. Introduce la serial pública y un código de activación de un solo uso. Tras validar ambos, el servidor obtiene y muestra el modelo, revisión, protocolo y canales desde su inventario técnico; el usuario nunca selecciona ni declara el modelo. Una serial desconocida, un código inválido/vencido/usado, un equipo reclamado o un modelo no clasificado se rechazan sin revelar su propietario.

La serial y el código de activación **no son** la credencial de comunicación del ESP32. La credencial de telemetría debe permanecer separada y protegida. El código de activación se almacena solo como hash, vence a los siete días y se consume en la misma transacción de vinculación. No se permite transferencia autónoma de un equipo entre instalaciones.

## Entrega necesaria del responsable del hardware

Antes de registrar un modelo, pedirle:

- código y nombre de modelo, revisión de placa y versión de protocolo;
- cadencia de publicación y lista de canales con magnitud y unidad exacta;
- formato de serial único impreso en equipo/etiqueta;
- versión de firmware, método de autenticación del equipo y referencia privada de credencial;
- ejemplo de telemetría válida, tratamiento de reloj inválido, desconexión y reintentos;
- pruebas de que las lecturas y canales coinciden con el equipo entregado.

Ejemplo **ilustrativo**, no un modelo físico registrado:

```json
{
  "codigo": "EJEMPLO-P1-R1",
  "nombre": "Prototipo ilustrativo",
  "revision_hardware": "R1",
  "protocolo_version": "1",
  "cadencia_s": 60,
  "canales": [
    {"canal": "flujo", "magnitud": "caudal_lmin", "unidad": "L/min"},
    {"canal": "nivel", "magnitud": "nivel_cm", "unidad": "cm"}
  ]
}
```

El equipo técnico registra un manifiesto revisado con `backend/scripts/register_prototype_model.py --manifest <archivo.json>`, luego provisiona cada serial con `python -m app.provision --serial <SERIAL> --modelo <CODIGO> --origen real --credencial-ref <referencia_privada> --firmware <version>`. El comando de provisionamiento entrega una activación: se envía por canal privado al propietario, nunca a Git ni logs. La interfaz de usuario solo recibe serial y activación. La configuración posterior de sensores se limita a los canales/magnitudes declarados para el modelo.

## Puesta en marcha pendiente

La migración `006_modelos_equipo.sql` crea el catálogo y añade `modelo_codigo` al inventario. Los equipos anteriores quedan sin modelo: un técnico debe clasificarlos tras verificar evidencia; no se infiere el modelo por serial o firmware. Antes de desplegar, respaldar la base, detener escritores, ejecutar `database/Invoke-Migrations.ps1 -Mode upgrade ... -MaintenanceConfirmed` y configurar `EXPECTED_SCHEMA_VERSION=006`. No se aplicó esta migración a una base real desde este repositorio.

Esta validación comprueba que la serial pertenece a un inventario provisionado por el equipo técnico. **No demuestra criptográficamente la identidad física del hardware**: eso requiere pruebas del firmware y de la credencial de comunicación en el piloto. Cloudflare Pages por sí solo no ejecuta FastAPI/MySQL ni la ingesta del ESP32.
