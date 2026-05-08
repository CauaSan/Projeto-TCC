from fastapi import APIRouter
from datetime import datetime
from app.services.gee_service import fetch_ndvi_latest
from app.models.schemas import StatusResponse, EstadoPlantacao

router = APIRouter()

@router.get("/", response_model=StatusResponse, summary="Status geral do sistema")
async def get_status():
    """
    Retorna snapshot rápido do sistema:
    - conexão com satélite
    - NDVI mais recente
    - estado da plantação
    - número de alertas ativos
    """
    ndvi_data = fetch_ndvi_latest(days_back=30)
    ndvi = ndvi_data["ndvi_medio"]

    if ndvi >= 0.55:
        estado = EstadoPlantacao.SAUDAVEL
        alertas = 0
    elif ndvi >= 0.35:
        estado = EstadoPlantacao.ALERTA
        alertas = 2
    else:
        estado = EstadoPlantacao.CRITICO
        alertas = 4

    return StatusResponse(
        satelite_conectado=ndvi_data.get("fonte") != "fallback_dev",
        ultima_imagem=ndvi_data["data_imagem"],
        ndvi_atual=round(ndvi, 4),
        estado_plantacao=estado,
        alertas_ativos=alertas,
        area_monitorada_ha=48.3,
        timestamp=datetime.utcnow(),
    )
