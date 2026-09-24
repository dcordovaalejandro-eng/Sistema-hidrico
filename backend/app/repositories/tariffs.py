"""Lectura del catálogo versionado y preservación del cálculo por contrato."""
import json
from decimal import Decimal

from app.repositories.auth import one, run


class TariffRepository:
    def __init__(self, connection):
        self.c = connection

    def contract(self, contract_id):
        return one(self.c, '''SELECT c.id,c.instalacion_id,c.empresa_id,c.categoria,
            c.inicio_ciclo,c.fin_ciclo,i.organizacion_id FROM contratos_agua c
            JOIN instalaciones i ON i.id=c.instalacion_id
            WHERE c.id=:id AND c.activo=TRUE AND i.activo=TRUE''', id=contract_id)

    def overlapping_tariffs(self, contract):
        return [dict(row) for row in run(self.c, '''SELECT t.id,t.empresa_id,t.categoria,
            t.vigente_desde,t.vigente_hasta,t.moneda,t.cargo_fijo,t.reglas_json,t.fuente_url
            FROM tarifas t WHERE t.empresa_id=:company AND t.categoria=:category
            AND t.vigente_desde<:cycle_end
            AND (t.vigente_hasta IS NULL OR t.vigente_hasta>:cycle_start)
            ORDER BY t.vigente_desde,t.id''', company=contract['empresa_id'],
            category=contract['categoria'], cycle_start=contract['inicio_ciclo'],
            cycle_end=contract['fin_ciclo']).mappings()]

    def tranches(self, tariff_id):
        return [dict(row) for row in run(self.c, '''SELECT desde_m3,hasta_m3,precio_m3
            FROM tarifa_tramos WHERE tarifa_id=:id ORDER BY desde_m3''', id=tariff_id).mappings()]

    def save(self, contract, origin, quote):
        run(self.c, '''INSERT INTO costos_estimados
            (contrato_id,inicio_ciclo,fin_ciclo,volumen_m3,importe,inferior,superior,detalle_json,origen)
            VALUES (:contract,:start,:end,:volume,:amount,NULL,NULL,:detail,:origin)''',
            contract=contract['id'], start=contract['inicio_ciclo'], end=contract['fin_ciclo'],
            volume=Decimal(str(quote['volumen_m3'])), amount=Decimal(str(quote['total'])),
            detail=json.dumps(quote, ensure_ascii=False), origin=origin)
        return one(self.c, 'SELECT LAST_INSERT_ID() AS id')['id']
