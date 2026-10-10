"""Cotización autorizada: tarifa de catálogo completa o rechazo explícito."""
import json

from pydantic import ValidationError

from app.core.errors import ServiceError
from app.models.tariffs import TariffPlan
from app.repositories.auth import audit
from app.repositories.tariffs import TariffRepository
from app.services.access import AccessService
from app.services.tariffs import estimate_cost


def select_plan(contract, versions, tranches):
    if not versions:
        raise ServiceError(422, 'TARIFA_AUSENTE', 'No existe tarifa para este proveedor, categoría y ciclo.')
    if len(versions) != 1:
        raise ServiceError(409, 'TARIFA_AMBIGUA', 'Hay versiones tarifarias superpuestas en el ciclo.')
    tariff = versions[0]
    if tariff['vigente_desde'] > contract['inicio_ciclo'] or (tariff['vigente_hasta'] is not None and
                                                               tariff['vigente_hasta'] < contract['fin_ciclo']):
        raise ServiceError(422, 'VIGENCIA_INCOMPLETA', 'Una sola tarifa debe cubrir todo el ciclo; no se presume prorrateo.')
    rules = tariff['reglas_json']
    if isinstance(rules, str):
        try:
            rules = json.loads(rules)
        except ValueError:
            raise ServiceError(422, 'TARIFA_INCOMPATIBLE', 'Reglas tarifarias no compatibles.') from None
    if not isinstance(rules, dict) or rules.get('schema_version') != 1 or not {
            'conceptos_fijos', 'impuesto_porcentaje'} <= rules.keys():
        raise ServiceError(422, 'TARIFA_INCOMPATIBLE', 'Declare explícitamente conceptos fijos e impuesto, incluso si son cero.')
    try:
        return TariffPlan.model_validate({
            'tarifa_id': str(tariff['id']), 'empresa_id': str(tariff['empresa_id']),
            'categoria': tariff['categoria'], 'vigente_desde': tariff['vigente_desde'],
            'vigente_hasta': tariff['vigente_hasta'], 'cargo_fijo': tariff['cargo_fijo'],
            'moneda': tariff['moneda'], 'fuente_url': tariff['fuente_url'], 'reglas': rules,
            'tramos': [{**row, 'concepto': f"Consumo {row['desde_m3']}–{row['hasta_m3'] or 'más'} m³"}
                       for row in tranches]})
    except ValidationError:
        raise ServiceError(422, 'TARIFA_INCOMPATIBLE', 'La tarifa tiene tramos o reglas no compatibles.') from None


class TariffQuoteService(AccessService):
    def quote(self, user, payload):
        with self.auth.repository.transaction() as c:
            self.auth._locked_user(c, user)
            repo = TariffRepository(c)
            contract = repo.contract(payload.contrato_id)
            if not contract:
                raise ServiceError(404, 'RECURSO_NO_DISPONIBLE', 'Contrato no disponible.')
            self.member(c, user, contract['organizacion_id'], ['administrador', 'operador'])
            # Analytics forecasts are currently per point/sensor and bounded by an
            # execution horizon; they are not a contract-cycle volume. Never price
            # a client-supplied forecast as though it were an authorized prediction.
            if payload.volumen_pronosticado_l:
                raise ServiceError(422, 'PRONOSTICO_NO_ALINEADO',
                    'El pronóstico debe provenir de una ejecución persistida y cubrir el ciclo tarifario completo.')
            versions = repo.overlapping_tariffs(contract)
            plan = select_plan(contract, versions, repo.tranches(versions[0]['id']) if len(versions) == 1 else [])
            total_l = payload.volumen_medido_l + payload.volumen_pronosticado_l
            try:
                quote = estimate_cost(total_l, plan)
            except ValueError as exc:
                raise ServiceError(422, 'VOLUMEN_NO_CUBIERTO', str(exc)) from None
            quote.update(contrato_id=str(contract['id']), instalacion_id=str(contract['instalacion_id']),
                         inicio_ciclo=contract['inicio_ciclo'].isoformat(),
                         fin_ciclo=contract['fin_ciclo'].isoformat(), origen=payload.origen,
                         volumen_medido_declarado_l=float(payload.volumen_medido_l),
                         volumen_pronosticado_declarado_l=float(payload.volumen_pronosticado_l),
                         fuente_pronostico='sin_pronostico',
                         tipo_estimacion='escenario_no_verificado',
                         supuestos=['El volumen medido fue declarado por el solicitante; no verificado contra medidor.',
                                    'No incorpora pronóstico: no hay una ejecución persistida alineada al ciclo del contrato.',
                                    'Una tarifa cubre todo el ciclo; sin prorrateo.',
                                    'No incluye conceptos ausentes de reglas_json.'])
            quote['estimacion_id'] = str(repo.save(contract, payload.origen, quote))
            audit(c, user['id'], 'tarifa.estimacion', 'costos_estimados', quote['estimacion_id'],
                  contract['organizacion_id'])
            return quote
