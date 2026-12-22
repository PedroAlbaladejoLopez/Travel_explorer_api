from fastapi import APIRouter, Depends
from models import Login, Register, PasswordChange
from services.auth_service import login as login_service, change_password, public_user, current
from services.user_service import create_user
from config.config import one

router = APIRouter()


@router.post('/api/auth/login')
def login(body: Login):
    """Autentica las credenciales y devuelve un token de acceso."""
    return login_service(body.username, body.password)


@router.post('/api/auth/register', status_code=201)
def register(body: Register):
    """Registra públicamente una cuenta con rol USER."""
    role_id = one("SELECT id FROM roles WHERE name='USER'")['id']
    return create_user(body, role_id)


@router.post('/api/auth/change-password')
def password_change(body: PasswordChange, user=Depends(current)):
    """Cambia la contraseña de la cuenta autenticada."""
    return change_password(user, body.username, body.old_password, body.new_password)


@router.get('/api/auth/me')
def me(user=Depends(current)):
    """Devuelve el perfil público de la cuenta autenticada."""
    return public_user(user)
