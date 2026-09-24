"""Conversión explicable de señales analíticas en avisos operativos."""
from hashlib import sha256


def incident_specs(result, disconnected, end):
    specs = {}
    for event in result['anomalias']:
        kind = 'consumo_inusual' if event['tipo'] == 'consumo_alto' else 'fuga_posible' if event['tipo'] in ('consumo_nocturno', 'flujo_continuo') else None
        if kind is None:
            continue
        item = {'tipo': kind, 'nivel': 'preventiva', 'mensaje': event['mensaje'],
                'punto_id': event['punto_id'], 'sensor_id': event['sensor_id'], 'dispositivo_id': None,
                'evidencia': {'fuente': 'anomalia_observada', **event}}
        specs[(kind, str(item['punto_id']), str(item['sensor_id']))] = item
    for risk in result['alertas']:
        kind = {'consumo_alto': 'consumo_inusual', 'fuga_posible': 'fuga_posible',
                'nivel_bajo': 'nivel_bajo'}.get(risk['tipo_alerta'])
        if not kind:
            continue
        key = (kind, str(risk['punto_id']), str(risk['sensor_id']))
        if key not in specs:
            specs[key] = {'tipo': kind, 'nivel': 'critica' if risk['severidad'] == 'critical' else 'preventiva',
                          'mensaje': risk['mensaje'], 'punto_id': risk['punto_id'],
                          'sensor_id': risk['sensor_id'], 'dispositivo_id': None,
                          'evidencia': {'fuente': 'riesgo_predictivo', **risk}}
    for device in disconnected:
        delay = (end - device['ultima_comunicacion']).total_seconds()
        item = {'tipo': 'comunicacion_perdida',
                'nivel': 'critica' if delay >= 2 * device['desconexion_s'] else 'preventiva',
                'mensaje': f"Dispositivo {device['uid']} sin comunicación; revisar energía, red y equipo.",
                'punto_id': None, 'sensor_id': None, 'dispositivo_id': device['id'],
                'evidencia': {'fuente': 'ultima_comunicacion', 'ultima_comunicacion': device['ultima_comunicacion'].isoformat(),
                             'desconexion_s': device['desconexion_s'], 'retraso_s': delay}}
        specs[(item['tipo'], str(device['id']), '')] = item
    for item in specs.values():
        # Un episodio diario como máximo por tipo y activo; un día nuevo puede crear otro.
        scope = (result['instalacion_id'], result['origen'], item['tipo'], item['punto_id'],
                 item['sensor_id'], item['dispositivo_id'], end.date().isoformat())
        item['dedup_key'] = sha256(repr(scope).encode()).hexdigest()
    return list(specs.values())
