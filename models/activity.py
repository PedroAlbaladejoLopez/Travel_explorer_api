from pydantic import Field
from .base import Model


class Activity(Model):
    """Datos editables de una actividad asociada a un destino."""
    destination_id: int
    name: str = Field(min_length=1)
    description: str = ''
    duration_minutes: int = Field(gt=0)
    price: float = Field(ge=0)
    image: str = ''


class ActivityUpdate(Activity):
    """Actividad editable con metadatos de respuesta y borrado lógico."""
    id: int | None = None
    isBorrado: bool | None = None
