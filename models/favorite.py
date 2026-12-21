from .base import Model


class Favorite(Model):
    """Destino que un usuario ha marcado como favorito."""
    destination_id: int
