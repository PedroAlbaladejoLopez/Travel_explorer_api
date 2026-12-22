from fastapi import HTTPException
from config.config import rows, one, write


def activity_public(activity):
    """Normaliza el estado lógico de una actividad para la respuesta API."""
    return activity | {'isBorrado': bool(activity['isBorrado'])}


def list_activities(destination_id=None):
    """Lista actividades disponibles, opcionalmente filtradas por destino."""
    return [activity_public(row) for row in rows('SELECT * FROM activities WHERE isBorrado=FALSE AND (? IS NULL OR destination_id=?)', (destination_id, destination_id))]


def list_destination_activities(destination_id):
    """Lista únicamente actividades disponibles para el catálogo del destino."""
    return [activity_public(row) for row in rows('SELECT * FROM activities WHERE destination_id=? AND isBorrado=FALSE', (destination_id,))]


def get_activity(activity_id):
    """Obtiene una actividad por ID, esté disponible o borrada."""
    return activity_public(one('SELECT * FROM activities WHERE id=?', (activity_id,)))


def get_active_activity(activity_id):
    """Obtiene una actividad solo si no está marcada como borrada."""
    return activity_public(one('SELECT * FROM activities WHERE id=? AND isBorrado=FALSE', (activity_id,)))


def insert_activity(data):
    """Inserta una actividad y devuelve el registro creado."""
    keys = list(data)
    activity_id = write(f"INSERT INTO activities ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_activity(activity_id)


def update_activity(activity_id, data):
    """Actualiza los campos indicados y devuelve la actividad resultante."""
    get_activity(activity_id)
    write('UPDATE activities SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), activity_id))
    return get_activity(activity_id)


def soft_delete_activity(activity_id):
    """Marca una actividad como borrada sin eliminar su fila ni referencias."""
    get_active_activity(activity_id)
    write('UPDATE activities SET isBorrado=TRUE WHERE id=?', (activity_id,))
    return {'deleted': activity_id}
