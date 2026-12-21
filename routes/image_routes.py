from fastapi import APIRouter, Depends, File, UploadFile
from services.auth_service import admin
from services.image_service import save_uploaded_image

router = APIRouter()


@router.post('/api/images/upload', status_code=201)
async def upload_destination_image(file: UploadFile = File(...), user=Depends(admin)):
    """Sube una imagen para destinos y devuelve su URL pública."""
    return await save_uploaded_image(file)


@router.post('/api/uploads/image', status_code=201, include_in_schema=False)
async def upload_destination_image_alias(file: UploadFile = File(...), user=Depends(admin)):
    """Expone la ruta alternativa de subida de imágenes."""
    return await save_uploaded_image(file)
