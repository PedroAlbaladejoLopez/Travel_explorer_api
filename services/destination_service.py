from repositories.destination_repository import list_destinations, get_destination, insert_destination, update_destination, delete_destination
from repositories.activity_repository import list_destination_activities
from services.maintenance_service import check_limit


def list_all(name='', country='', continent='', user_id=None, city=''):
    """Filtra destinos y agrega la información de favoritos del usuario."""
    return list_destinations(name, country, continent, user_id, city)


def get(destination_id):
    """Obtiene un destino junto a sus actividades disponibles."""
    destination = get_destination(destination_id)
    return destination | {'activities': list_destination_activities(destination_id)}


def create(body):
    """Crea un destino con los campos ya validados."""
    destination = insert_destination(body.model_dump())
    check_limit('destinations')
    return destination


def update(destination_id, body):
    """Actualiza los datos editables de un destino."""
    return update_destination(destination_id, body.model_dump(exclude_none=True))


def delete(destination_id):
    """Borra lógicamente un destino y conserva sus referencias."""
    return delete_destination(destination_id)
