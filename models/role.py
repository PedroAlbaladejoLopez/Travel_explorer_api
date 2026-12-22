from pydantic import Field
from config import config_limits
from .base import Model


class Role(Model):
    """Representa uno de los roles fijos de la aplicación."""
    name: str = Field(max_length=config_limits.MAX_ROLE_NAME_LENGTH)
