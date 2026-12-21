import uuid
from fastapi import HTTPException, UploadFile
from config import IMAGES_DIR

allowed_types = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif', 'image/svg+xml': '.svg'}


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
    return {'url': f'/images/{filename}', 'filename': filename}
