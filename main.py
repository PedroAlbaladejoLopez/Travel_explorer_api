import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config.config import CORS_ORIGINS, DB as CONFIG_DB, IMAGES_DIR
from repositories.database_repository import init_database
from routes.auth_routes import router as auth_router
from routes.role_routes import router as role_router
from routes.user_routes import router as user_router
from routes.destination_routes import router as destination_router
from routes.activity_routes import router as activity_router
from routes.trip_routes import router as trip_router
from routes.favorite_routes import router as favorite_router
from routes.image_routes import router as image_router
from routes.database_routes import router as database_router
from routes.statistics_routes import router as statistics_router
from services.maintenance_service import check_initial_limits, check_scheduled_reset, run_scheduler

DB = CONFIG_DB


def report_scheduler_failure(task):
    if not task.cancelled():
        error = task.exception()
        if error is not None:
            logging.getLogger(__name__).error(
                'La tarea de reinicio programado ha terminado inesperadamente',
                exc_info=(type(error), error, error.__traceback__),
            )


@asynccontextmanager
async def lifespan(app):
    """Inicializa la base de datos al arrancar la aplicación."""
    init_database()
    app.state.maintenance_lock = asyncio.Lock()
    check_scheduled_reset(datetime.now(timezone.utc))
    check_initial_limits()
    scheduler = asyncio.create_task(run_scheduler(app.state.maintenance_lock))
    scheduler.add_done_callback(report_scheduler_failure)
    try:
        yield
    finally:
        scheduler.cancel()
        with suppress(asyncio.CancelledError):
            await scheduler


class MaintenanceMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        async with scope['app'].state.maintenance_lock:
            await self.app(scope, receive, send)


app = FastAPI(title='Travel Explorer API', version='1.0.0', lifespan=lifespan)
app.add_middleware(MaintenanceMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=['*'], allow_headers=['*'])


@app.get('/')
def root():
    """Devuelve el nombre de la API y el enlace a su documentación."""
    return {'name': 'Travel Explorer API', 'docs': '/docs'}


app.mount('/images', StaticFiles(directory=IMAGES_DIR), name='images')

for router in (
    auth_router,
    role_router,
    user_router,
    destination_router,
    activity_router,
    trip_router,
    favorite_router,
    image_router,
    database_router,
    statistics_router,
):
    app.include_router(router)
