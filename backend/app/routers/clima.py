from fastapi import APIRouter
from app.services.clima_service import buscar_previsao
from app.models.schemas import ClimaResponse

router = APIRouter()

@router.get("/previsao", response_model=ClimaResponse, summary="Previsão climática + impacto agrícola")
async def get_previsao_clima():
    """
    Busca previsão de 7 dias via Open-Meteo (API gratuita).
    Interpreta impacto de temperatura, chuva e umidade na lavoura.
    Sugere janela ideal para irrigação e emite alertas climáticos.
    """
    return await buscar_previsao()
