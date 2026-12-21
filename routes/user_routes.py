from fastapi import APIRouter, Depends
from models import UserInput
from services.auth_service import admin
from services.user_service import list_all, get, create, update, delete

router = APIRouter()


@router.get('/api/users')
def users(user=Depends(admin)):
    """Lista todas las cuentas sin datos sensibles."""
    return list_all()


@router.get('/api/users/{i}')
def user(i: int, user=Depends(admin)):
    """Obtiene una cuenta por ID sin exponer su contraseña."""
    return get(i)


@router.post('/api/users', status_code=201)
def user_create(body: UserInput, user=Depends(admin)):
    """Crea una cuenta administrativa con el rol indicado."""
    return create(body)


@router.put('/api/users/{i}')
def user_update(i: int, body: UserInput, user=Depends(admin)):
    """Actualiza los datos y permisos de una cuenta."""
    return update(i, body, user)


@router.delete('/api/users/{i}')
def user_delete(i: int, user=Depends(admin)):
    """Elimina una cuenta excepto la del administrador actual."""
    return delete(i, user)
