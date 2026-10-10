import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.gzip import GZipMiddleware

from app.api.health import router
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.invitations import router as invitations_router
from app.api.analytics import router as analytics_router
from app.api.tariffs import router as tariffs_router
from app.api.iot import router as iot_router
from app.services.mail import SmtpMailer
from app.repositories.auth import AuthRepository
from app.services.auth import AuthService
from app.core.config import Settings
from app.core.errors import ServiceError
from app.repositories.database import DatabaseRepository, create_database_engine
from app.services.health import ReadinessService

logger = logging.getLogger('hidrico')


def error(request: Request, status: int, code: str, message: str, details=None):
    request_id = getattr(request.state, 'request_id', str(uuid4()))
    headers = {'X-Request-ID': request_id, 'Cache-Control': 'no-store'}
    if status == 503:
        headers['Retry-After'] = '5'
    return JSONResponse(status_code=status, headers=headers, content={
        'codigo': code, 'mensaje': message, 'request_id': request_id,
        'detalles': details or [],
    })


def create_app(settings: Settings | None = None, repository=None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = None
        repo = repository
        if repo is None:
            engine = create_database_engine(settings)
            repo = DatabaseRepository(engine)
        app.state.readiness = ReadinessService(repo, settings.expected_schema_version)
        app.state.auth = AuthService(AuthRepository(engine), settings) if engine is not None else None
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()

    app = FastAPI(title='Sistema Hídrico — backend implementado', version='0.1.0',
                  description='Hito 8: identidad, sesiones y consultas autorizadas. Ver README para pendientes.',
                  lifespan=lifespan,
                  docs_url='/docs' if settings.app_env != 'pilot' else None,
                  redoc_url=None,
                  openapi_url='/openapi.json' if settings.app_env != 'pilot' else None)
    app.state.settings = settings
    app.state.mailer = SmtpMailer(settings)
    app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_credentials=True, allow_methods=['GET', 'POST', 'PATCH', 'DELETE'],
                       allow_headers=['X-Diagnostics-Token', 'Authorization', 'Content-Type', 'X-CSRF-Token'],
                       expose_headers=['X-Request-ID', 'Server-Timing'])

    @app.middleware('http')
    async def request_context(request: Request, call_next):
        request.state.request_id = str(uuid4())
        start = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            # No imprimir la excepción ni URL/query/cuerpo potencialmente sensibles.
            response = error(request, 500, 'ERROR_INTERNO', 'Error interno del servidor.')
        duration_ms = (time.monotonic() - start) * 1000
        response.headers['X-Request-ID'] = request.state.request_id
        response.headers['Server-Timing'] = f'app;dur={duration_ms:.1f}'
        # La API, HTML y flujos con tokens nunca se almacenan. Los recursos
        # estáticos sí pueden reutilizarse durante una navegación o recarga.
        path = request.url.path
        suffix = path.rsplit('/', 1)[-1].rsplit('.', 1)
        extension = suffix[1].lower() if len(suffix) == 2 else ''
        cacheable = response.status_code == 200 and not path.startswith(('/api/', '/health/'))
        if cacheable and extension in ('css', 'js'):
            response.headers['Cache-Control'] = 'public, max-age=300'
        elif cacheable and extension in ('png', 'webp', 'svg'):
            response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        else:
            response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        route = request.scope.get('route')
        route_path = getattr(route, 'path', 'unmatched')
        logger.info('request_id=%s method=%s route=%s status=%s duration_ms=%.1f',
                    request.state.request_id, request.method, route_path,
                    response.status_code, duration_ms)
        return response

    @app.exception_handler(ServiceError)
    async def service_error(request, exc):
        response = error(request, exc.status, exc.code, exc.message)
        if exc.status == 429:
            response.headers['Retry-After'] = str(settings.auth_window_seconds)
        if exc.status == 401:
            response.headers['WWW-Authenticate'] = 'Bearer'
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Omitir input/ctx/msg para no reflejar secretos ni objetos no serializables.
        details = [{'campo': '.'.join(str(v) for v in item['loc'])[:120],
                    'codigo': item['type'][:60]} for item in exc.errors()[:32]]
        malformed = any(item['type'] == 'json_invalid' for item in exc.errors())
        return error(request, 400 if malformed else 422,
                     'JSON_INVALIDO' if malformed else 'VALIDACION',
                     'Solicitud inválida.', details)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        codes = {404: 'RECURSO_NO_DISPONIBLE', 405: 'METODO_NO_PERMITIDO'}
        response = error(request, exc.status_code, codes.get(exc.status_code, 'SOLICITUD_RECHAZADA'),
                         'La operación solicitada no está disponible.')
        if exc.headers and 'Allow' in exc.headers:
            response.headers['Allow'] = exc.headers['Allow']
        return response

    app.include_router(router)
    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(invitations_router)
    app.include_router(analytics_router)
    app.include_router(tariffs_router)
    app.include_router(iot_router)
    web_dir = Path(__file__).resolve().parents[2] / 'web'
    if web_dir.is_dir():
        def static_file(path):
            return lambda: FileResponse(path)

        # Mismo origen para cookies HttpOnly/CSRF; compatibilidad con enlaces emitidos.
        email_pages = {
            'verificar_email': web_dir / 'verificar-email.html',
            'recuperar_password': web_dir / 'restablecer-password.html',
            'invitacion': web_dir / 'dashboard.html',
        }
        for purpose, page in email_pages.items():
            app.add_api_route('/web/' + purpose, static_file(page), methods=['GET'], include_in_schema=False)
        def simulated_dashboard():
            return RedirectResponse('/dashboard?origen=simulado', status_code=303)

        # The simulated experience uses the authenticated account and dashboard;
        # never publish a second, unauthenticated dashboard with fixed figures.
        for path in ('/demo', '/demo.html', '/web/demo.html'):
            app.add_api_route(path, simulated_dashboard, methods=['GET'], include_in_schema=False)
        app.mount('/web', StaticFiles(directory=web_dir, html=True), name='web')
        # Railway sirve también la web bajo el mismo origen. Las rutas son
        # explícitas para no ocultar endpoints que una aplicación agregue luego.
        app.add_api_route('/', static_file(web_dir / 'index.html'), methods=['GET'], include_in_schema=False)
        app.add_api_route('/dashboard', static_file(web_dir / 'dashboard.html'), methods=['GET'], include_in_schema=False)
        app.add_api_route('/dashboard/configuraciones', static_file(web_dir / 'dashboard.html'), methods=['GET'], include_in_schema=False)
        for path in web_dir.iterdir():
            if path.is_file() and path.suffix in ('.html', '.css', '.js'):
                if path.name == 'demo.html':
                    continue
                app.add_api_route('/' + path.name, static_file(path), methods=['GET'], include_in_schema=False)
                if path.suffix == '.html' and path.name != 'index.html':
                    app.add_api_route('/' + path.stem, static_file(path), methods=['GET'], include_in_schema=False)
        for directory in ('assets', 'data'):
            if (web_dir / directory).is_dir():
                app.mount('/' + directory, StaticFiles(directory=web_dir / directory), name='site-' + directory)
    return app


app = create_app()
