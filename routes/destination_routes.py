from fastapi import APIRouter, Depends
from models import Destination, DestinationUpdate
from services.auth_service import current, admin
from services.destination_service import list_all, get, create, update, delete

router = APIRouter()


@router.get('/api/destinations')
def destinations(name: str = '', country: str = '', continent: str = '', city: str = '', user=Depends(current)):
    """Lista destinos filtrados y enriquecidos con datos de favoritos."""
    return list_all(name, country, continent, user['id'], city)


@router.get('/api/destinations/{i}')
def destination(i: int, user=Depends(current)):
    """Obtiene el detalle de un destino y sus actividades disponibles."""
    return get(i)


@router.post('/api/destinations', status_code=201)
def destination_create(body: Destination, user=Depends(admin)):
    """Crea un destino del catálogo como ADMIN."""
    return create(body)


@router.put('/api/destinations/{i}')
def destination_update(i: int, body: DestinationUpdate, user=Depends(admin)):
    """Actualiza los datos de un destino existente como ADMIN."""
    return update(i, body)


@router.delete('/api/destinations/{i}')
def destination_delete(i: int, user=Depends(admin)):
    """Marca un destino como borrado sin eliminar sus referencias."""
    return delete(i)
