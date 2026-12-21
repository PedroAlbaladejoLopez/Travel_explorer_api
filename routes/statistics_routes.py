from fastapi import APIRouter, Depends
from services.auth_service import current
from services.favorite_service import statistics

router = APIRouter()


@router.get('/api/statistics/top-destinations')
def top(user=Depends(current)):
    """Devuelve el ranking de destinos con más favoritos."""
    return statistics()
