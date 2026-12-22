from fastapi import APIRouter, Depends
from models import Activity, ActivityUpdate
from services.auth_service import current, admin
from services.destination_service import get as get_destination
from services.activity_service import list_all, list_destination, get, create, update, delete

router = APIRouter()


@router.get('/api/activities')
def activities(destination_id: int | None = None, user=Depends(current)):
    """Lista actividades disponibles, opcionalmente filtradas por destino."""
    return list_all(destination_id)


@router.get('/api/destinations/{i}/activities')
def destination_activities(i: int, user=Depends(current)):
    """Lista las actividades disponibles de un destino del catálogo."""
    get_destination(i)
    return list_destination(i)


@router.get('/api/activities/{i}')
def activity(i: int, user=Depends(current)):
    """Obtiene una actividad y su estado de borrado lógico."""
    return get(i)


@router.post('/api/activities', status_code=201)
def activity_create(body: Activity, user=Depends(admin)):
    """Crea una actividad en el catálogo como ADMIN."""
    return create(body)


@router.put('/api/activities/{i}')
def activity_update(i: int, body: ActivityUpdate, user=Depends(admin)):
    """Actualiza una actividad o cambia su estado lógico como ADMIN."""
    return update(i, body)


@router.delete('/api/activities/{i}')
def activity_delete(i: int, user=Depends(admin)):
    """Marca la actividad como borrada sin eliminarla físicamente."""
    return delete(i)
