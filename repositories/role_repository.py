from config.config import rows, one


def list_roles():
    """Lista los roles disponibles en la base de datos."""
    return rows('SELECT * FROM roles')


def get_role(role_id):
    """Obtiene un rol por ID o genera 404 si no existe."""
    result = rows('SELECT * FROM roles WHERE id=?', (role_id,))
    if not result:
        from fastapi import HTTPException
        raise HTTPException(404, 'Recurso no encontrado')
    return result[0]
