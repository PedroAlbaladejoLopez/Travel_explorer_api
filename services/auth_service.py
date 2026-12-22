import time
import secrets
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from config.config import password_hash, verify_password
from config import config_security
from repositories.user_repository import find_user_by_username, get_user, update_password

security = HTTPBearer(auto_error=False)


def public_user(user):
    """Quita datos sensibles y estructura el rol para respuestas públicas."""
    return {key: value for key, value in user.items() if key not in ('password_hash', 'role_id', 'role_name')} | {'role': {'id': user['role_id'], 'name': user['role_name']}}


def create_access_token(user_id):
    """Emite un token JWT único con la duración configurada."""
    return jwt.encode({'sub': str(user_id), 'exp': int(time.time()) + config_security.ACCESS_TOKEN_EXPIRE_SECONDS, 'jti': secrets.token_hex(16)}, config_security.JWT_SECRET, algorithm=config_security.JWT_ALGORITHM)


def login(username, password):
    """Verifica credenciales y emite un token JWT."""
    users = find_user_by_username(username)
    if not users or not verify_password(password, users[0]['password_hash']):
        raise HTTPException(401, 'Credenciales incorrectas')
    user = users[0]
    return {'access_token': create_access_token(user['id']), 'token_type': 'bearer', 'user': public_user(user)}


def change_password(user, username, old_password, new_password):
    """Cambia la contraseña de la cuenta autenticada tras verificar sus credenciales."""
    if user['username'] != username or not verify_password(old_password, user['password_hash']):
        raise HTTPException(401, 'Credenciales incorrectas')
    if not update_password(user['id'], user['password_hash'], password_hash(new_password)):
        raise HTTPException(409, 'La contraseña ha cambiado; vuelve a intentarlo')
    return {'message': 'Contraseña actualizada', 'access_token': create_access_token(user['id']), 'token_type': 'bearer'}


def current(token: HTTPAuthorizationCredentials | None = Depends(security)):
    """Valida el token Bearer y resuelve la cuenta asociada."""
    try:
        if not token:
            raise ValueError()
        user_id = int(jwt.decode(token.credentials, config_security.JWT_SECRET, algorithms=[config_security.JWT_ALGORITHM], options={'require': ['exp', 'sub']})['sub'])
        return get_user(user_id)
    except (ValueError, jwt.PyJWTError, HTTPException):
        raise HTTPException(401, 'Token inválido o caducado', headers={'WWW-Authenticate': 'Bearer'})


def admin(user=Depends(current)):
    """Restringe la operación a cuentas con rol ADMIN."""
    if user['role_name'] != 'ADMIN':
        raise HTTPException(403, 'Requiere ADMIN')
    return user


def owner(user, user_id):
    """Permite acceso al propietario del recurso o a ADMIN."""
    if user['role_name'] != 'ADMIN' and user['id'] != user_id:
        raise HTTPException(403, 'Recurso de otro usuario')
