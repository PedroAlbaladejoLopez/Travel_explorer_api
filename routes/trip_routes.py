from typing import Literal

from fastapi import APIRouter, Depends
from models import Trip, TripDestination, TripActivity
from services.auth_service import current
from services import trip_service

router = APIRouter()


@router.get('/api/trips')
def trips(user=Depends(current)):
    """Lista los viajes visibles para la cuenta autenticada."""
    return trip_service.list_all(user)


@router.post('/api/trips', status_code=201)
def trip_create(body: Trip, user=Depends(current)):
    """Crea un viaje propiedad del usuario autenticado."""
    return trip_service.create(body, user)


@router.get('/api/trips/{i}')
def trip(i: int, user=Depends(current)):
    """Devuelve el viaje junto con su itinerario calculado."""
    return trip_service.get(i, user)


@router.get('/api/trips/{i}/summary')
def trip_summary(i: int, user=Depends(current)):
    """Devuelve los totales y el detalle del itinerario."""
    return trip_service.summary(i, user)


@router.put('/api/trips/{i}')
def trip_update(i: int, body: Trip, user=Depends(current)):
    """Actualiza un viaje propio o accesible por ADMIN."""
    return trip_service.update(i, body, user)


@router.delete('/api/trips/{i}')
def trip_delete(i: int, user=Depends(current)):
    """Elimina un viaje autorizado y sus selecciones."""
    return trip_service.delete(i, user)


@router.get('/api/trips/{i}/destinations')
def td_list(i: int, user=Depends(current)):
    """Lista los destinos seleccionados en el viaje."""
    return trip_service.destination_list(i, user)


@router.post('/api/trips/{i}/destinations', status_code=201)
def td_create(i: int, body: TripDestination, user=Depends(current)):
    """Añade un destino del catálogo al itinerario."""
    return trip_service.destination_create(i, body, user)


@router.get('/api/trips/{i}/destinations/{j}')
def td_get(i: int, j: int, user=Depends(current)):
    """Obtiene una selección de destino dentro del viaje."""
    return trip_service.destination_get(i, j, user)


@router.put('/api/trips/{i}/destinations/{j}')
def td_update(i: int, j: int, body: TripDestination, user=Depends(current)):
    """Actualiza una selección de destino existente."""
    return trip_service.destination_update(i, j, body, user)


@router.delete('/api/trips/{i}/destinations/{j}')
def td_delete(i: int, j: int, user=Depends(current)):
    """Elimina una selección de destino del itinerario."""
    return trip_service.destination_delete(i, j, user)


@router.get('/api/trips/{i}/destinations/{j}/activities')
def ta_list(i: int, j: int, user=Depends(current)):
    """Lista actividades seleccionadas para el destino del viaje."""
    return trip_service.activity_list(i, j, user)


@router.post('/api/trips/{i}/destinations/{j}/activities', status_code=201)
def ta_create(i: int, j: int, body: TripActivity, user=Depends(current)):
    """Selecciona una actividad disponible para el destino indicado."""
    return trip_service.activity_create(i, j, body, user)


@router.get('/api/trips/{i}/destinations/{j}/activities/{k}')
def ta_get(i: int, j: int, k: int, user=Depends(current)):
    """Obtiene una actividad seleccionada con sus datos de catálogo."""
    return trip_service.activity_get(i, j, k, user)


@router.put('/api/trips/{i}/destinations/{j}/activities/{k}')
def ta_update(i: int, j: int, k: int, body: TripActivity, user=Depends(current)):
    """Sustituye la actividad asociada a una selección."""
    return trip_service.activity_update(i, j, k, body, user)


@router.patch('/api/trips/{i}/destinations/{j}/activities/{k}/participants')
def ta_change_participants(i: int, j: int, k: int, accion: Literal['aumentar', 'disminuir'], user=Depends(current)):
    """Aumenta o disminuye en uno los participantes, con mínimo de uno."""
    return trip_service.activity_change_participants(i, j, k, accion, user)


@router.delete('/api/trips/{i}/destinations/{j}/activities/{k}')
def ta_delete(i: int, j: int, k: int, user=Depends(current)):
    """Quita una actividad seleccionada del destino del viaje."""
    return trip_service.activity_delete(i, j, k, user)
