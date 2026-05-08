from fastapi import APIRouter
from app.services.gee_service import fetch_ndvi_latest
from app.services.ia_service import gerar_diagnostico
from app.models.schemas import IAResponse

router = APIRouter()

@router.get("/diagnostico", response_model=IAResponse, summary="Diagnóstico completo por IA")
async def get_diagnostico():
    """
    Pipeline completo de IA:
    1. Busca pixels NDVI via GEE/Sentinel-2
    2. Detecta outliers com Z-score
    3. Clusteriza zonas com KMeans
    4. Aplica heurísticas por limiar NDVI
    5. Retorna diagnósticos, recomendações e índice de risco
    """
    raw = fetch_ndvi_latest(days_back=30)
    return gerar_diagnostico(
        pixels=raw["pixels_array"],
        ndvi_medio=raw["ndvi_medio"],
        ndvi_std=raw["ndvi_std"],
        area_ha=48.3,
        n_pixels=raw["n_pixels"],
    )
