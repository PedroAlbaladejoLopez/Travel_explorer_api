from pydantic import Field
from .base import Model


class Login(Model):
    """Credenciales requeridas para iniciar sesión."""
    username: str
    password: str


class Register(Login):
    """Datos validados para registrar una cuenta pública USER."""
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    email: str = Field(min_length=3, max_length=200)
