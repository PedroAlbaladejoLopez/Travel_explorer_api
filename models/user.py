from .auth import Register


class UserInput(Register):
    """Datos de usuario administrables, incluido el rol asignado."""
    role_id: int
