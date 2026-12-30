from config.config import rows, one, write


def list_favorites(user_id, role_name):
    """Lista favoritos propios o todos cuando el rol es ADMIN."""
    return rows("SELECT f.*,d.name,d.city,d.country,d.image FROM favorites f JOIN destinations d ON d.id=f.destination_id WHERE d.isBorrado=FALSE AND (f.user_id=? OR ?='ADMIN')", (user_id, role_name))


def get_favorite(favorite_id):
    """Obtiene un favorito por su identificador."""
    return one('SELECT * FROM favorites WHERE id=?', (favorite_id,))


def insert_favorite(data):
    """Inserta un favorito y devuelve el registro creado."""
    keys = list(data)
    favorite_id = write(f"INSERT INTO favorites ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_favorite(favorite_id)


def update_favorite(favorite_id, data):
    """Actualiza un favorito existente."""
    get_favorite(favorite_id)
    write('UPDATE favorites SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), favorite_id))
    return get_favorite(favorite_id)


def delete_favorite(favorite_id):
    """Elimina un favorito por su identificador."""
    get_favorite(favorite_id)
    write('DELETE FROM favorites WHERE id=?', (favorite_id,))
    return {'deleted': favorite_id}


def mark_favorite(user_id, destination_id):
    """Marca un destino como favorito sin duplicar la relación."""
    write('INSERT OR IGNORE INTO favorites(user_id,destination_id) VALUES (?,?)', (user_id, destination_id))


def unmark_favorite(user_id, destination_id):
    """Elimina la relación de favorito del usuario y destino."""
    write('DELETE FROM favorites WHERE user_id=? AND destination_id=?', (user_id, destination_id))


def top_destinations():
    """Devuelve los diez destinos con más favoritos, desempate por nombre."""
    return rows('SELECT d.id destination_id,d.name,d.city,d.country,count(f.id) favorites FROM destinations d LEFT JOIN favorites f ON f.destination_id=d.id WHERE d.isBorrado=FALSE GROUP BY d.id ORDER BY favorites DESC,d.name LIMIT 10')
