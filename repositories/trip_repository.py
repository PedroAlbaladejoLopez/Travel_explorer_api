from fastapi import HTTPException
from config.config import database, rows, one, write


def get_trip(trip_id):
    """Obtiene un viaje por su identificador."""
    return one('SELECT * FROM trips WHERE id=?', (trip_id,))


def list_trips(user_id, role_name):
    """Lista viajes del usuario o todos los viajes para ADMIN."""
    return rows("SELECT * FROM trips WHERE user_id=? OR ?='ADMIN'", (user_id, role_name))


def insert_trip(data):
    """Inserta un viaje y devuelve el registro creado."""
    keys = list(data)
    trip_id = write(f"INSERT INTO trips ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_trip(trip_id)


def update_trip(trip_id, data):
    """Actualiza un viaje existente y devuelve sus datos actuales."""
    get_trip(trip_id)
    write('UPDATE trips SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), trip_id))
    return get_trip(trip_id)


def delete_trip(trip_id):
    """Elimina un viaje y deja que SQLite aplique sus cascadas."""
    get_trip(trip_id)
    write('DELETE FROM trips WHERE id=?', (trip_id,))
    return {'deleted': trip_id}


def list_trip_destinations(trip_id):
    """Lista destinos seleccionados en el orden del itinerario."""
    return rows('SELECT * FROM trip_destinations WHERE trip_id=? ORDER BY visit_order,id', (trip_id,))


def get_trip_destination(trip_id, destination_selection_id):
    """Obtiene una selección de destino dentro del viaje indicado."""
    return one('SELECT * FROM trip_destinations WHERE id=? AND trip_id=?', (destination_selection_id, trip_id))


def insert_trip_destination(data):
    """Añade un destino al viaje y devuelve la selección creada."""
    keys = list(data)
    selection_id = write(f"INSERT INTO trip_destinations ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_trip_destination(data['trip_id'], selection_id)


def update_trip_destination(selection_id, data):
    """Actualiza los datos de una selección de destino."""
    get_trip_destination_row(selection_id)
    write('UPDATE trip_destinations SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), selection_id))
    return get_trip_destination_row(selection_id)


def get_trip_destination_row(selection_id):
    """Obtiene una selección de destino por su ID global."""
    return one('SELECT * FROM trip_destinations WHERE id=?', (selection_id,))


def delete_trip_destination(selection_id):
    """Elimina una selección de destino por su identificador."""
    get_trip_destination_row(selection_id)
    write('DELETE FROM trip_destinations WHERE id=?', (selection_id,))
    return {'deleted': selection_id}


def list_trip_activities(selection_id):
    """Lista actividades seleccionadas para un destino del viaje."""
    return rows('SELECT * FROM trip_activities WHERE trip_destination_id=?', (selection_id,))


def get_trip_activity(selection_id, selection_activity_id):
    """Obtiene una actividad seleccionada dentro del destino indicado."""
    return one('SELECT * FROM trip_activities WHERE id=? AND trip_destination_id=?', (selection_activity_id, selection_id))


def insert_trip_activity(data):
    """Añade una actividad seleccionada y devuelve su relación creada."""
    keys = list(data)
    selection_id = write(f"INSERT INTO trip_activities ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_trip_activity(data['trip_destination_id'], selection_id)


def update_trip_activity(selection_activity_id, data):
    """Actualiza la actividad asociada a una selección existente."""
    get_trip_activity_row(selection_activity_id)
    write('UPDATE trip_activities SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), selection_activity_id))
    return get_trip_activity_row(selection_activity_id)


def change_trip_activity_participants(selection_id, selection_activity_id, change):
    """Modifica el número de participantes de forma atómica."""
    with database() as connection:
        cursor = connection.execute(
            'UPDATE trip_activities SET participants=MAX(1, participants+?) '
            'WHERE id=? AND trip_destination_id=?',
            (change, selection_activity_id, selection_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(404, 'Recurso no encontrado')
        return dict(connection.execute(
            'SELECT * FROM trip_activities WHERE id=? AND trip_destination_id=?',
            (selection_activity_id, selection_id),
        ).fetchone())


def get_trip_activity_row(selection_activity_id):
    """Obtiene una selección de actividad por su ID global."""
    return one('SELECT * FROM trip_activities WHERE id=?', (selection_activity_id,))


def delete_trip_activity(selection_activity_id):
    """Elimina una selección de actividad del itinerario."""
    get_trip_activity_row(selection_activity_id)
    write('DELETE FROM trip_activities WHERE id=?', (selection_activity_id,))
    return {'deleted': selection_activity_id}
