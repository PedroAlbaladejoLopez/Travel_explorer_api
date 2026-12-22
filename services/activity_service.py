from fastapi import HTTPException
from config.config import rows
from repositories.activity_repository import list_activities, list_destination_activities, get_activity, get_active_activity, insert_activity, update_activity, soft_delete_activity
from repositories.destination_repository import get_active_destination
from services.maintenance_service import check_limit


def list_all(destination_id=None):
    """Lista actividades disponibles, con filtro opcional."""
    return list_activities(destination_id)


def list_destination(destination_id):
    """Lista las actividades todavía disponibles para un destino."""
    return list_destination_activities(destination_id)


def get(activity_id):
    """Obtiene una actividad sin ocultar su estado de borrado lógico."""
    return get_activity(activity_id)


def create(body):
    """Crea una actividad a partir del modelo validado."""
    get_active_destination(body.destination_id)
    activity = insert_activity(body.model_dump())
    check_limit('activities')
    return activity


def update(activity_id, body):
    """Actualiza o reactiva una actividad respetando referencias de viajes."""
    old = get_activity(activity_id)
    if old['destination_id'] != body.destination_id and rows('SELECT id FROM trip_activities WHERE activity_id=?', (activity_id,)):
        raise HTTPException(409, 'Actividad utilizada en viajes')
    if old['destination_id'] != body.destination_id:
        get_active_destination(body.destination_id)
    data = body.model_dump(exclude={'id', 'isBorrado'})
    if body.isBorrado is not None:
        data['isBorrado'] = body.isBorrado
    return update_activity(activity_id, data)


def delete(activity_id):
    """Borra lógicamente una actividad para conservar sus referencias."""
    get_active_activity(activity_id)
    return soft_delete_activity(activity_id)
