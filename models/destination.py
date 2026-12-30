from pydantic import Field
from config import config_limits
from .base import Model


class Destination(Model):
    """Datos validados de un destino turístico del catálogo."""
    name: str = Field(min_length=1, max_length=config_limits.MAX_DESTINATION_NAME_LENGTH)
    city: str = Field(min_length=1, max_length=config_limits.MAX_DESTINATION_CITY_LENGTH)
    country: str = Field(max_length=config_limits.MAX_DESTINATION_COUNTRY_LENGTH)
    continent: str = Field(max_length=config_limits.MAX_DESTINATION_CONTINENT_LENGTH)
    description: str = Field(default='', max_length=config_limits.MAX_DESTINATION_DESCRIPTION_LENGTH)
    image: str = Field(default='', max_length=config_limits.MAX_DESTINATION_IMAGE_LENGTH)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class DestinationUpdate(Destination):
    """Destino editable con estado de borrado lógico opcional."""
    isBorrado: bool | None = None
