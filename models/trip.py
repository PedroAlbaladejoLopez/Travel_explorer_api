from pydantic import Field
from config import config_limits
from .base import Model


class Trip(Model):
    """Preferencias y datos principales de un viaje."""
    name: str = Field(min_length=1, max_length=config_limits.MAX_TRIP_NAME_LENGTH)
    description: str = Field(default='', max_length=config_limits.MAX_TRIP_DESCRIPTION_LENGTH)
    start_date: str | None = Field(default=None, max_length=config_limits.MAX_TRIP_START_DATE_LENGTH)
    hours_per_day: int = Field(default=8, ge=1, le=24)


class TripDestination(Model):
    """Configuración de un destino seleccionado dentro de un viaje."""
    destination_id: int
    visit_order: int = Field(default=1, ge=1)
    extra_minutes: int = Field(default=0, ge=0)


class TripActivity(Model):
    """Referencia a una actividad seleccionada para un destino del viaje."""
    activity_id: int
    participants: int = Field(default=1, ge=1, strict=True)
