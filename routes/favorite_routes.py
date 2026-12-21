from fastapi import APIRouter, Depends
from models import Favorite
from services.auth_service import current
from services.favorite_service import list_all, create, get, update, delete, mark, unmark

router = APIRouter()


@router.get('/api/favorites')
def favorites(user=Depends(current)):
    """Lista favoritos propios o globales según el rol."""
    return list_all(user)


@router.post('/api/favorites', status_code=201)
def favorite_create(body: Favorite, user=Depends(current)):
    """Crea un favorito para la cuenta autenticada."""
    return create(body, user)


@router.get('/api/favorites/{i}')
def favorite(i: int, user=Depends(current)):
    """Obtiene un favorito propio o accesible por ADMIN."""
    return get(i, user)


@router.put('/api/favorites/{i}')
def favorite_update(i: int, body: Favorite, user=Depends(current)):
    """Actualiza un favorito tras comprobar que pertenece al usuario."""
    return update(i, body, user)


@router.delete('/api/favorites/{i}')
def favorite_delete(i: int, user=Depends(current)):
    """Elimina un favorito propio o accesible por ADMIN."""
    return delete(i, user)


@router.put('/api/destinations/{i}/favorite')
def mark_destination(i: int, user=Depends(current)):
    """Marca idempotentemente un destino como favorito."""
    return mark(i, user)


@router.delete('/api/destinations/{i}/favorite')
def unmark_destination(i: int, user=Depends(current)):
    """Desmarca idempotentemente un destino como favorito."""
    return unmark(i, user)
