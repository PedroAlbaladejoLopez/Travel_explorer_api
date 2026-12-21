from pydantic import Field
from .base import Model


class Destination(Model):
    """Datos validados de un destino turístico del catálogo."""
    name: str = Field(min_length=1)
    country: str
    continent: str
    description: str = ''
    image: str = ''
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
