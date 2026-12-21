from config import rows, one, write


def list_destinations(name='', country='', continent='', user_id=None):
    """Filtra destinos, añade conteo de favoritos y ordena por ID."""
    return rows('SELECT d.*, (SELECT count(*) FROM favorites f WHERE f.destination_id=d.id) favorite_count, EXISTS(SELECT 1 FROM favorites f WHERE f.destination_id=d.id AND f.user_id=?) is_favorite FROM destinations d WHERE name LIKE ? AND country LIKE ? AND continent LIKE ? ORDER BY d.id ASC', (user_id, '%' + name + '%', '%' + country + '%', '%' + continent + '%'))


def get_destination(destination_id):
    """Obtiene un destino por su identificador."""
    return one('SELECT * FROM destinations WHERE id=?', (destination_id,))


def insert_destination(data):
    """Inserta un destino y devuelve el registro creado."""
    keys = list(data)
    destination_id = write(f"INSERT INTO destinations ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_destination(destination_id)


def update_destination(destination_id, data):
    """Actualiza un destino existente y devuelve sus datos actuales."""
    get_destination(destination_id)
    write('UPDATE destinations SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), destination_id))
    return get_destination(destination_id)


def delete_destination(destination_id):
    """Elimina un destino si las restricciones relacionales lo permiten."""
    get_destination(destination_id)
    write('DELETE FROM destinations WHERE id=?', (destination_id,))
    return {'deleted': destination_id}
