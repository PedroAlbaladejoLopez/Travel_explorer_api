from fastapi import APIRouter, Depends
from models import Role
from services.auth_service import admin
from services.role_service import list_all, get, fixed_create, fixed_update, fixed_delete

router = APIRouter()


@router.get('/api/roles')
def roles(user=Depends(admin)):
    """Lista los roles fijos de la aplicación."""
    return list_all()


@router.get('/api/roles/{i}')
def role(i: int, user=Depends(admin)):
    """Obtiene un rol por su identificador."""
    return get(i)


@router.post('/api/roles', status_code=201)
def role_create(body: Role, user=Depends(admin)):
    """Rechaza la creación porque los roles del sistema son fijos."""
    return fixed_create()


@router.put('/api/roles/{i}')
def role_update(i: int, body: Role, user=Depends(admin)):
    """Valida que un rol conserve su nombre fijo."""
    return fixed_update(i, body)


@router.delete('/api/roles/{i}')
def role_delete(i: int, user=Depends(admin)):
    """Rechaza la eliminación de los roles del sistema."""
    return fixed_delete(i)
