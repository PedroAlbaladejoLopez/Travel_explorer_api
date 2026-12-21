from repositories.destination_repository import list_destinations, get_destination, insert_destination, update_destination, delete_destination
from repositories.activity_repository import list_destination_activities


def list_all(name='', country='', continent='', user_id=None):
    """Filtra destinos y agrega la información de favoritos del usuario."""
    return list_destinations(name, country, continent, user_id)


def get(destination_id):
    """Obtiene un destino junto a sus actividades disponibles."""
    destination = get_destination(destination_id)
    return destination | {'activities': list_destination_activities(destination_id)}


def create(body):
    """Crea un destino con los campos ya validados."""
    return insert_destination(body.model_dump())


def update(destination_id, body):
    """Actualiza los datos editables de un destino."""
    return update_destination(destination_id, body.model_dump())


def delete(destination_id):
    """Elimina un destino si no está protegido por referencias activas."""
    return delete_destination(destination_id)
