from fastapi import HTTPException
from repositories.role_repository import list_roles, get_role


def list_all():
    """Devuelve los roles fijos de la aplicación."""
    return list_roles()


def get(role_id):
    """Obtiene un rol por su identificador."""
    return get_role(role_id)


def fixed_create():
    """Rechaza la creación porque los roles del sistema son inmutables."""
    raise HTTPException(409, 'Los dos roles del sistema son fijos')


def fixed_update(role_id, body):
    """Permite conservar el nombre del rol, pero no modificarlo."""
    role = get_role(role_id)
    if body.name != role['name']:
        raise HTTPException(409, 'Rol fijo')
    return role


def fixed_delete(role_id):
    """Rechaza el borrado de roles fijos del sistema."""
    get_role(role_id)
    raise HTTPException(409, 'Rol fijo')
