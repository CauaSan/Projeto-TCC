from fastapi import APIRouter, Query
from app.services.gee_service import fetch_ndvi_history
from app.models.schemas import HistoricoResponse, PontoHistorico, EstadoPlantacao

router = APIRouter()

def _estado(ndvi: float) -> EstadoPlantacao:
    if ndvi >= 0.55: return EstadoPlantacao.SAUDAVEL
    if ndvi >= 0.35: return EstadoPlantacao.ALERTA
    return EstadoPlantacao.CRITICO

@router.get("/", response_model=HistoricoResponse, summary="Série histórica de NDVI")
async def get_historico(
    n_imagens: int = Query(8, ge=2, le=24, description="Número de imagens históricas")
):
    """
    Retorna série temporal de NDVI com N imagens Sentinel-2.
    Calcula tendência (crescente/decrescente/estável).
    """
    serie_raw = fetch_ndvi_history(n_images=n_imagens)

    serie = [
        PontoHistorico(
            data=p["data"],
            ndvi_medio=round(p["ndvi_medio"], 4),
            ndvi_std=round(p["ndvi_std"], 4),
            cobertura_nuvens_pct=p["cobertura_nuvens_pct"],
            estado=_estado(p["ndvi_medio"]),
            satelite="Sentinel-2 L2A",
        )
        for p in serie_raw
    ]

    if len(serie) >= 2:
        delta = serie[-1].ndvi_medio - serie[0].ndvi_medio
        tendencia = "crescente" if delta > 0.05 else ("decrescente" if delta < -0.05 else "estável")
    else:
        delta = 0.0
        tendencia = "estável"

    return HistoricoResponse(
        periodo_inicio=serie[0].data,
        periodo_fim=serie[-1].data,
        n_imagens=len(serie),
        serie=serie,
        tendencia=tendencia,
        variacao_total=round(delta, 4),
    )
