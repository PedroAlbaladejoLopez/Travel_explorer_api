from repositories.database_repository import reset_database
from config.config import rows
from services.image_service import remove_non_seed_images


def reset():
    """Reinicia la base y elimina las imágenes ajenas a los datos iniciales."""
    result = reset_database()
    images = rows('SELECT image FROM destinations UNION SELECT image FROM activities')
    remove_non_seed_images({row['image'] for row in images})
    return result
