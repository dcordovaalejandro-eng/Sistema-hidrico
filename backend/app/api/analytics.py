from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.api.auth import current_user, service
from app.models.analytics import AlertPatch, AnalyticsQuery
from app.services.analytics.service import AnalyticsService

router = APIRouter(prefix='/api/v1/analytics', tags=['analítica'])
QueryModel = Annotated[AnalyticsQuery, Query()]
AlertId = Annotated[str, Path(pattern=r'^[a-f0-9]{64}$')]


def analytics_service(request: Request):
    return AnalyticsService(service(request))


@router.get('/patterns')
def patterns(q: QueryModel, user=Depends(current_user), svc=Depends(analytics_service)):
    result = svc.calculate(user, q)
    return {**{k: v for k, v in result.items() if k not in ('predicciones', 'alertas')},
            'estado': result['estado'] if result['patrones'] else 'historial insuficiente',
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
