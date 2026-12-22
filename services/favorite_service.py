from repositories.favorite_repository import list_favorites, get_favorite, insert_favorite, update_favorite, delete_favorite, mark_favorite, unmark_favorite, top_destinations
from services.auth_service import owner
from repositories.destination_repository import get_active_destination
from services.maintenance_service import check_limit


def list_all(user):
    """Devuelve favoritos propios o globales según el rol."""
    return list_favorites(user['id'], user['role_name'])


def create(body, user):
    """Crea un favorito asociado al usuario autenticado."""
    get_active_destination(body.destination_id)
    favorite = insert_favorite(body.model_dump() | {'user_id': user['id']})
    check_limit('favorites')
    return favorite


def get(favorite_id, user):
    """Obtiene un favorito tras comprobar que pertenece al usuario."""
    favorite = get_favorite(favorite_id)
    owner(user, favorite['user_id'])
    return favorite


def update(favorite_id, body, user):
    """Actualiza un favorito después de validar la propiedad."""
    get(favorite_id, user)
    get_active_destination(body.destination_id)
    return update_favorite(favorite_id, body.model_dump())


def delete(favorite_id, user):
    """Elimina un favorito propio o accesible por ADMIN."""
    get(favorite_id, user)
    return delete_favorite(favorite_id)


def mark(destination_id, user):
    """Marca un destino como favorito de forma idempotente."""
    get_active_destination(destination_id)
    mark_favorite(user['id'], destination_id)
    check_limit('favorites')
    return {'is_favorite': True}


def unmark(destination_id, user):
    """Quita el favorito del usuario sin fallar si ya no existe."""
    unmark_favorite(user['id'], destination_id)
    return {'is_favorite': False}


def statistics():
    """Obtiene el ranking de destinos con más favoritos."""
    return top_destinations()
