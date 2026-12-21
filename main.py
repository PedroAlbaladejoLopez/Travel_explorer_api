from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import CORS_ORIGINS, DB as CONFIG_DB, IMAGES_DIR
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

DB = CONFIG_DB


@asynccontextmanager
async def lifespan(app):
    """Inicializa la base de datos al arrancar la aplicación."""
    init_database()
    yield


app = FastAPI(title='Travel Explorer API', version='1.0.0', lifespan=lifespan)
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
