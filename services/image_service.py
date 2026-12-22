import uuid
from fastapi import HTTPException, UploadFile
from config.config import IMAGES_DIR

allowed_types = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif', 'image/svg+xml': '.svg'}
image_extensions = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg', '.bmp', '.tif', '.tiff', '.avif', '.ico', '.heic', '.heif', '.jfif'}


def remove_non_seed_images(seed_images):
    """Elimina imágenes locales que no estén referenciadas por la semilla."""
    for path in IMAGES_DIR.rglob('*'):
        if (path.is_file() and path.suffix.lower() in image_extensions
                and f"/images/{path.relative_to(IMAGES_DIR).as_posix()}" not in seed_images):
            path.unlink()


async def save_uploaded_image(file: UploadFile):
    """Valida y guarda una imagen con nombre único y URL pública."""
    if file.content_type not in allowed_types:
        raise HTTPException(415, 'Formato de imagen no permitido')
    data = await file.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, 'La imagen supera el límite de 10 MB')
    if not data:
        raise HTTPException(400, 'El archivo está vacío')
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    filename = f'{uuid.uuid4().hex}{allowed_types[file.content_type]}'
    (IMAGES_DIR / filename).write_bytes(data)
    from services.maintenance_service import check_limit
    check_limit('images')
    return {'url': f'/images/{filename}', 'filename': filename}
