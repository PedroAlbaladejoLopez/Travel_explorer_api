from pydantic import Field
from config import config_limits
from .base import Model


class Login(Model):
    """Credenciales requeridas para iniciar sesión."""
    username: str = Field(max_length=config_limits.MAX_USERNAME_LENGTH)
    password: str = Field(max_length=config_limits.MAX_PASSWORD_LENGTH)


class Register(Login):
    """Datos validados para registrar una cuenta pública USER."""
    username: str = Field(min_length=3, max_length=config_limits.MAX_USERNAME_LENGTH)
    password: str = Field(min_length=8, max_length=config_limits.MAX_PASSWORD_LENGTH)
    email: str = Field(min_length=3, max_length=config_limits.MAX_EMAIL_LENGTH)


class PasswordChange(Model):
    """Credenciales actuales y nueva contraseña de la cuenta autenticada."""
    username: str = Field(max_length=config_limits.MAX_USERNAME_LENGTH)
    old_password: str = Field(max_length=config_limits.MAX_PASSWORD_LENGTH)
    new_password: str = Field(min_length=8, max_length=config_limits.MAX_PASSWORD_LENGTH)
