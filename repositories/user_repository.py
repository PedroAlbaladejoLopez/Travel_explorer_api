from fastapi import HTTPException
from config.config import database, rows, one, write

USER_SQL = 'SELECT u.*,r.name role_name FROM users u JOIN roles r ON r.id=u.role_id'


def list_users():
    """Lista usuarios junto con el nombre legible de su rol."""
    return rows(USER_SQL)


def get_user(user_id):
    """Obtiene un usuario por ID o responde con 404."""
    return one(USER_SQL + ' WHERE u.id=?', (user_id,))


def find_user_by_username(username):
    """Busca cuentas por nombre de usuario para autenticar."""
    return rows(USER_SQL + ' WHERE u.username=?', (username,))


def insert_user(data):
    """Inserta una cuenta y devuelve sus datos con rol."""
    keys = list(data)
    user_id = write(f"INSERT INTO users ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})", tuple(data.values()))
    return get_user(user_id)


def update_user(user_id, data):
    """Actualiza una cuenta existente y devuelve su estado actual."""
    get_user(user_id)
    write('UPDATE users SET ' + ','.join(key + '=?' for key in data) + ' WHERE id=?', (*data.values(), user_id))
    return get_user(user_id)


def update_password(user_id, old_hash, new_hash):
    """Actualiza el hash solo si no ha cambiado desde su verificación."""
    with database() as connection:
        result = connection.execute(
            'UPDATE users SET password_hash=? WHERE id=? AND password_hash=?',
            (new_hash, user_id, old_hash),
        )
        return result.rowcount == 1


def delete_user(user_id):
    """Elimina una cuenta por su identificador."""
    get_user(user_id)
    write('DELETE FROM users WHERE id=?', (user_id,))
    return {'deleted': user_id}
