from fastapi import HTTPException
from config.config import password_hash
from repositories.user_repository import list_users, get_user, insert_user, update_user, delete_user
from repositories.role_repository import get_role
from services.auth_service import public_user
from services.maintenance_service import check_limit


def create_user(body, role_id):
    """Crea una cuenta guardando la contraseña como hash scrypt."""
    user = insert_user({'username': body.username, 'email': body.email, 'password_hash': password_hash(body.password), 'role_id': role_id})
    check_limit('users')
    return public_user(user)


def list_all():
    """Lista usuarios sin exponer hashes ni campos internos del rol."""
    return [public_user(user) for user in list_users()]


def get(user_id):
    """Obtiene un usuario en formato público."""
    return public_user(get_user(user_id))


def create(body):
    """Crea un usuario administrativo con el rol solicitado."""
    return create_user(body, body.role_id)


def update(user_id, body, current_user):
    """Actualiza una cuenta y evita que ADMIN cambie su propio rol."""
    if user_id == current_user['id'] and body.role_id != current_user['role_id']:
        raise HTTPException(409, 'No puedes cambiar tu propio rol')
    updated = update_user(user_id, {'username': body.username, 'email': body.email, 'password_hash': password_hash(body.password), 'role_id': body.role_id})
    return public_user(updated)


def delete(user_id, current_user):
    """Elimina una cuenta excepto la del administrador actual."""
    if user_id == current_user['id']:
        raise HTTPException(409, 'No puedes eliminar tu propia cuenta')
    return delete_user(user_id)
