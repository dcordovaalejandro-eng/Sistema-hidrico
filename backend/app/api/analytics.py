from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.api.auth import current_user, service
from app.models.analytics import AlertPatch, AnalyticsQuery, IncidentFeedback, IncidentPatch
from app.services.analytics.service import AnalyticsService

router = APIRouter(prefix='/api/v1/analytics', tags=['analítica'])
QueryModel = Annotated[AnalyticsQuery, Query()]
AlertId = Annotated[str, Path(pattern=r'^[a-f0-9]{64}$')]
IncidentId = Annotated[int, Path(gt=0)]


def analytics_service(request: Request):
    return AnalyticsService(service(request))


@router.get('/overview')
def overview(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    """Devuelve el panel analítico con una sola lectura y un solo cálculo.

    Los endpoints específicos se conservan para clientes que sólo necesitan una
    sección. El dashboard puede usar este endpoint para no calcular dos veces el
    mismo rango de mediciones.
    """
    result = svc.calculate(user, q)
    if q.variable is None:
        return result
    return {
        **result,
        'predicciones': [row for row in result['predicciones'] if row['variable'] == q.variable],
        'alertas': [row for row in result['alertas'] if row['variable'] == q.variable],
    }


@router.get('/patterns')
def patterns(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    result = svc.calculate(user, q)
    return {**{k: v for k, v in result.items() if k not in ('predicciones', 'alertas')},
            'estado': result['estado'] if result['patrones'] or result['anomalias'] else 'historial insuficiente',
            'datos': result['patrones']}


@router.get('/predictions')
def predictions(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    result = svc.calculate(user, q)
    data = [r for r in result['predicciones'] if q.variable is None or r['variable'] == q.variable]
    return {'estado': result['estado'] if data else 'historial insuficiente', 'instalacion_id': result['instalacion_id'], 'origen': result['origen'],
            'datos': data,
            'riesgos': [r for r in result['alertas'] if q.variable is None or r['variable'] == q.variable],
            'series_insuficientes': result['series_insuficientes']}


@router.post('/runs')
def calculate(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.calculate(user, q, persist=True)


@router.get('/alerts')
def alerts(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.alerts(user, q)


@router.get('/alerts/{alert_id}')
def alert(alert_id: AlertId, q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.alerts(user, q, alert_id)


@router.patch('/alerts/{alert_id}')
def patch_alert(alert_id: AlertId, q: QueryModel, body: AlertPatch,
                user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.update(user, q, alert_id, body.estado)


@router.get('/incidents')
def incidents(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.incidents(user, q)


@router.get('/incidents/{alert_id}')
def incident(alert_id: IncidentId, q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.incidents(user, q, alert_id)


@router.patch('/incidents/{alert_id}')
def patch_incident(alert_id: IncidentId, q: QueryModel, body: IncidentPatch,
                   user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.update_incident(user, q, alert_id, body.estado)


@router.get('/incidents/{alert_id}/history')
def incident_history(alert_id: IncidentId, q: QueryModel,
                     user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.incident_history(user, q, alert_id)


@router.post('/incidents/{alert_id}/feedback',status_code=201)
def incident_feedback(alert_id:IncidentId,q:QueryModel,body:IncidentFeedback,
                      user=Depends(current_user),svc=Depends(analytics_service)):
    return svc.incident_feedback(user,q,alert_id,body)


@router.get('/incidents/{alert_id}/feedback')
def incident_feedback_history(alert_id:IncidentId,q:QueryModel,
                              user=Depends(current_user),svc=Depends(analytics_service)):
    return svc.incident_feedback_history(user,q,alert_id)


@router.get('/notifications')
def notifications(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    return svc.notifications(user, q)
