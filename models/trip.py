from pydantic import Field
from .base import Model


class Trip(Model):
    """Preferencias y datos principales de un viaje."""
    name: str = Field(min_length=1)
    description: str = ''
    start_date: str | None = None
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
