import asyncio
import logging
import sqlite3
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from config import config_limits
from config.config import get_db_path, one
from services.database_service import reset
from services import image_service

logger = logging.getLogger(__name__)
MADRID = ZoneInfo('Europe/Madrid')


def limits():
    return {
        'images': config_limits.MAX_IMAGES,
        'destinations': config_limits.MAX_DESTINATIONS,
        'activities': config_limits.MAX_ACTIVITIES,
        'trips': config_limits.MAX_TRIPS,
        'trip_destinations': config_limits.MAX_TRIP_DESTINATIONS,
        'trip_activities': config_limits.MAX_TRIP_ACTIVITIES,
        'users': config_limits.MAX_USERS,
        'favorites': config_limits.MAX_FAVORITES,
        'roles': config_limits.MAX_ROLES,
    }


def count_resource(resource):
    if resource == 'images':
        return sum(1 for path in image_service.IMAGES_DIR.rglob('*') if path.is_file())
    if resource not in limits():
        raise ValueError(f'Recurso desconocido: {resource}')
    return one(f'SELECT COUNT(*) AS count FROM {resource}')['count']


def check_limit(resource):
    maximum = limits()[resource]
    if count_resource(resource) > maximum:
        logger.warning('Límite superado para %s; reiniciando los datos', resource)
        reset()
        if count_resource(resource) > maximum:
            logger.error('El límite de %s sigue superado tras el reinicio', resource)
        raise HTTPException(409, 'Se superó el límite; los datos se han reiniciado y el recurso no se conservó')


def check_initial_limits():
    for resource, maximum in limits().items():
        if count_resource(resource) > maximum:
            logger.warning('Límite superado al arrancar para %s; reiniciando los datos', resource)
            reset()
            remaining = [name for name, limit in limits().items() if count_resource(name) > limit]
            if remaining:
                logger.error('Límites aún superados tras el reinicio: %s', ', '.join(remaining))
            return


def scheduled_slots(now):
    local = now.astimezone(MADRID)
    slots = [
        datetime.combine(local.date() + timedelta(days=offset), time(hour), MADRID).astimezone(timezone.utc)
        for offset in (-1, 0, 1)
        for hour in (10, 22)
    ]
    now_utc = now.astimezone(timezone.utc)
    return max(slot for slot in slots if slot <= now_utc), min(slot for slot in slots if slot > now_utc)


def schedule_path():
    return Path(str(get_db_path()) + '.reset-schedule')


def write_schedule(path, slot):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(slot.isoformat(), encoding='utf-8')
    temporary.replace(path)


def check_scheduled_reset(now):
    latest, _ = scheduled_slots(now)
    path = schedule_path()
    if not path.exists():
        write_schedule(path, latest)
        return False
    last = datetime.fromisoformat(path.read_text(encoding='utf-8'))
    if last.tzinfo is None:
        raise ValueError('El registro de reinicio no contiene zona horaria')
    if latest > last:
        logger.info('Ejecutando el reinicio programado de %s', latest.isoformat())
        reset()
        write_schedule(path, latest)
        return True
    return False


async def run_scheduler(lock):
    while True:
        try:
            async with lock:
                check_scheduled_reset(datetime.now(timezone.utc))
        except (OSError, sqlite3.Error, HTTPException, ValueError):
            logger.exception('Error al ejecutar el reinicio programado; se volverá a intentar')
        _, next_slot = scheduled_slots(datetime.now(timezone.utc))
        delay = (next_slot - datetime.now(timezone.utc)).total_seconds()
        await asyncio.sleep(min(60, max(0.1, delay)))
