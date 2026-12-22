from pydantic import Field
from config import config_limits
from .base import Model


class Activity(Model):
    """Datos editables de una actividad asociada a un destino."""
    destination_id: int
    name: str = Field(min_length=1, max_length=config_limits.MAX_ACTIVITY_NAME_LENGTH)
    description: str = Field(default='', max_length=config_limits.MAX_ACTIVITY_DESCRIPTION_LENGTH)
    duration_minutes: int = Field(gt=0)
    price: float = Field(ge=0)
    image: str = Field(default='', max_length=config_limits.MAX_ACTIVITY_IMAGE_LENGTH)


class ActivityUpdate(Activity):
    """Actividad editable con metadatos de respuesta y borrado lógico."""
    id: int | None = None
    isBorrado: bool | None = None
