import time
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from config import SECRET, verify_password
from repositories.user_repository import find_user_by_username, get_user

security = HTTPBearer(auto_error=False)


def public_user(user):
    """Quita datos sensibles y estructura el rol para respuestas públicas."""
    return {key: value for key, value in user.items() if key not in ('password_hash', 'role_id', 'role_name')} | {'role': {'id': user['role_id'], 'name': user['role_name']}}


def login(username, password):
    """Verifica credenciales y emite un token JWT de una hora."""
    users = find_user_by_username(username)
    if not users or not verify_password(password, users[0]['password_hash']):
        raise HTTPException(401, 'Credenciales incorrectas')
    user = users[0]
    return {'access_token': jwt.encode({'sub': str(user['id']), 'exp': int(time.time()) + 3600}, SECRET, algorithm='HS256'), 'token_type': 'bearer', 'user': public_user(user)}


def current(token: HTTPAuthorizationCredentials | None = Depends(security)):
    """Valida el token Bearer y resuelve la cuenta asociada."""
    try:
        if not token:
            raise ValueError()
        user_id = int(jwt.decode(token.credentials, SECRET, algorithms=['HS256'], options={'require': ['exp', 'sub']})['sub'])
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
