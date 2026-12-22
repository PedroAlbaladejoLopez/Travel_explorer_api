from fastapi import APIRouter, Depends
from services.auth_service import admin
from services.database_service import reset

router = APIRouter()


@router.post('/api/database/reset')
def database_reset(user=Depends(admin)):
    """Reinicia la base y elimina imágenes que no sean iniciales; requiere ADMIN."""
    return reset()
