from fastapi import APIRouter, Query
from datetime import datetime
import numpy as np

from app.services.gee_service import fetch_ndvi_latest
from app.models.schemas import NDVIResponse, ZonaInfo, EstadoPlantacao, TipoProblema
from app.core.config import settings

router = APIRouter()


def _estado_por_ndvi(ndvi: float) -> EstadoPlantacao:
    if ndvi >= 0.55: return EstadoPlantacao.SAUDAVEL
    if ndvi >= 0.35: return EstadoPlantacao.ALERTA
    return EstadoPlantacao.CRITICO


def _problema_por_ndvi(ndvi: float):
    if ndvi < 0.10: return TipoProblema.SOLO_EXPOSTO
    if ndvi < 0.20: return TipoProblema.FALHA_PLANTIO
    if ndvi < 0.35: return TipoProblema.ESTRESSE_HIDRICO
    if ndvi < 0.45: return TipoProblema.IRRIGACAO
    if ndvi < 0.55: return TipoProblema.DEFENSIVOS
    return None


@router.get("/atual", response_model=NDVIResponse, summary="NDVI atual da fazenda")
async def get_ndvi_atual(
    days_back: int = Query(30, ge=1, le=90, description="Janela de busca em dias")
):
    """
    Busca a imagem Sentinel-2 mais recente via GEE,
    calcula NDVI e retorna estatísticas completas por zona.
    """
    raw = fetch_ndvi_latest(days_back=days_back)
    pixels: np.ndarray = raw["pixels_array"]
    area_ha = 48.3
    n_px = raw["n_pixels"]

    # Divide pixels em 8 zonas sintéticas (simulando grid espacial)
    zona_ids = ["N-1","N-2","N-3","N-4","S-1","S-2","O-1","O-2"]
    np.random.seed(42)
    np.random.shuffle(pixels)
    chunks = np.array_split(pixels[:min(len(pixels), 8000)], 8)

    zonas: list[ZonaInfo] = []
    for i, (zid, chunk) in enumerate(zip(zona_ids, chunks)):
        if len(chunk) == 0:
            continue
        zndvi  = float(np.mean(chunk))
        zstd   = float(np.std(chunk))
        # Z-score com numpy puro — sem scipy
        z_scores = np.abs((chunk - zndvi) / zstd) if zstd > 0 else np.zeros_like(chunk)
        anomalos = int((z_scores > settings.ZSCORE_THRESHOLD).sum())

        zonas.append(ZonaInfo(
            zona_id=zid,
            ndvi_medio=round(zndvi, 4),
            ndvi_min=round(float(np.min(chunk)), 4),
            ndvi_max=round(float(np.max(chunk)), 4),
            ndvi_std=round(zstd, 4),
            pixels_total=len(chunk),
            pixels_anomalos=anomalos,
            cluster_kmeans=i % settings.KMEANS_N_CLUSTERS,
            estado=_estado_por_ndvi(zndvi),
            problema_detectado=_problema_por_ndvi(zndvi),
        ))

    return NDVIResponse(
        data_imagem=raw["data_imagem"],
        cobertura_nuvens_pct=raw["cobertura_nuvens_pct"],
        ndvi_medio=round(raw["ndvi_medio"], 4),
        ndvi_std=round(raw["ndvi_std"], 4),
        ndvi_min=round(raw["ndvi_min"], 4),
        ndvi_max=round(raw["ndvi_max"], 4),
        area_hectares=area_ha,
        n_pixels=n_px,
        zonas=zonas,
        processado_em=datetime.utcnow(),
    )
