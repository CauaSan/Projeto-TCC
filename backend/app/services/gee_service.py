"""
Serviço Google Earth Engine — Sentinel-2 NDVI
Autentica via Service Account, filtra nuvens e calcula NDVI real.
"""

import logging
from datetime import date, datetime, timedelta
from typing import Optional
import numpy as np

logger = logging.getLogger("pipagro.gee")

# GEE é importado de forma lazy para não quebrar o boot se não estiver instalado
try:
    import ee
    GEE_AVAILABLE = True
except ImportError:
    GEE_AVAILABLE = False
    logger.warning("earthengine-api não instalado — modo offline ativado.")

from app.core.config import settings


def _init_gee():
    """Inicializa autenticação GEE com project ID obrigatório."""
    if not GEE_AVAILABLE:
        return False
    try:
        if settings.GEE_SERVICE_ACCOUNT and settings.GEE_KEY_FILE:
            credentials = ee.ServiceAccountCredentials(
                settings.GEE_SERVICE_ACCOUNT,
                settings.GEE_KEY_FILE,
            )
            ee.Initialize(credentials, project=settings.GEE_PROJECT_ID)
        else:
            # Autenticação padrão com project ID (~/.config/earthengine)
            ee.Initialize(project=settings.GEE_PROJECT_ID)
        logger.info(f"GEE autenticado com sucesso — projeto: {settings.GEE_PROJECT_ID}")
        return True
    except Exception as exc:
        logger.error(f"Falha ao autenticar GEE: {exc}")
        return False


_gee_ready = _init_gee()


def _get_farm_geometry() -> "ee.Geometry":
    """Retorna o polígono da fazenda como ee.Geometry."""
    coords = settings.FARM_POLYGON
    return ee.Geometry.Polygon([coords])


def _mask_clouds_s2(image: "ee.Image") -> "ee.Image":
    """
    Máscara de nuvens usando a banda SCL do Sentinel-2 L2A.
    SCL values: 4=vegetação, 5=solo, 6=água, 8-9-10=nuvem/sombra
    """
    scl = image.select("SCL")
    clear = scl.neq(8).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(3))
    return image.updateMask(clear)


def _compute_ndvi(image: "ee.Image") -> "ee.Image":
    """NDVI = (B8 - B4) / (B8 + B4)"""
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
    return image.addBands(ndvi)


def fetch_ndvi_latest(days_back: int = 30) -> dict:
    """
    Busca a imagem Sentinel-2 mais recente (com < 20% de nuvens),
    calcula NDVI e retorna estatísticas para o polígono da fazenda.

    Returns:
        dict com ndvi_medio, ndvi_std, ndvi_min, ndvi_max,
             data_imagem, cobertura_nuvens_pct, pixels_array (np.array 1-D)
    """
    if not _gee_ready:
        logger.warning("GEE indisponível — retornando dados simulados para desenvolvimento.")
        return _fallback_ndvi()

    try:
        farm = _get_farm_geometry()
        end   = datetime.utcnow()
        start = end - timedelta(days=days_back)

        collection = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(farm)
            .filterDate(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
            .map(_mask_clouds_s2)
            .map(_compute_ndvi)
            .select("NDVI")
            .sort("system:time_start", False)   # mais recente primeiro
        )

        image = collection.first()

        # Estatísticas reduzidas sobre o polígono
        stats = image.reduceRegion(
            reducer=ee.Reducer.mean()
                    .combine(ee.Reducer.stdDev(), sharedInputs=True)
                    .combine(ee.Reducer.min(),    sharedInputs=True)
                    .combine(ee.Reducer.max(),    sharedInputs=True)
                    .combine(ee.Reducer.count(),  sharedInputs=True),
            geometry=farm,
            scale=10,
            maxPixels=1e9,
        ).getInfo()

        # Data da imagem
        ts_ms = image.get("system:time_start").getInfo()
        data_imagem = date.fromtimestamp(ts_ms / 1000)

        # Cobertura de nuvens da imagem escolhida
        nuvens = image.get("CLOUDY_PIXEL_PERCENTAGE").getInfo()

        # Array de pixels para IA (amostra)
        sample = image.sample(
            region=farm, scale=10, numPixels=5000, seed=42, geometries=False
        )
        pixels = np.array([f["properties"]["NDVI"] for f in sample.getInfo()["features"]])
        pixels = pixels[~np.isnan(pixels)]

        return {
            "ndvi_medio":            float(stats.get("NDVI_mean", 0)),
            "ndvi_std":              float(stats.get("NDVI_stdDev", 0)),
            "ndvi_min":              float(stats.get("NDVI_min", 0)),
            "ndvi_max":              float(stats.get("NDVI_max", 0)),
            "n_pixels":              int(stats.get("NDVI_count", 0)),
            "cobertura_nuvens_pct":  float(nuvens),
            "data_imagem":           data_imagem,
            "pixels_array":          pixels,
            "fonte":                 "gee_real",
        }

    except Exception as exc:
        logger.error(f"Erro ao buscar NDVI no GEE: {exc}")
        return _fallback_ndvi()


def fetch_ndvi_history(n_images: int = 8) -> list[dict]:
    """
    Busca série histórica de N imagens Sentinel-2 para o polígono,
    retornando NDVI médio por data.
    """
    if not _gee_ready:
        return _fallback_history()

    try:
        farm = _get_farm_geometry()
        end   = datetime.utcnow()
        start = end - timedelta(days=365)

        collection = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(farm)
            .filterDate(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
            .map(_mask_clouds_s2)
            .map(_compute_ndvi)
            .select("NDVI")
            .sort("system:time_start")
        )

        n = collection.size().getInfo()
        imgs = collection.toList(min(n, n_images))
        results = []

        for i in range(min(n, n_images)):
            img  = ee.Image(imgs.get(i))
            stats = img.reduceRegion(
                reducer=ee.Reducer.mean().combine(
                    ee.Reducer.stdDev(), sharedInputs=True),
                geometry=farm, scale=10, maxPixels=1e9,
            ).getInfo()
            ts_ms = img.get("system:time_start").getInfo()
            nuvens = img.get("CLOUDY_PIXEL_PERCENTAGE").getInfo()
            results.append({
                "data":                 date.fromtimestamp(ts_ms / 1000),
                "ndvi_medio":           float(stats.get("NDVI_mean", 0)),
                "ndvi_std":             float(stats.get("NDVI_stdDev", 0)),
                "cobertura_nuvens_pct": float(nuvens),
            })

        return results

    except Exception as exc:
        logger.error(f"Erro ao buscar histórico GEE: {exc}")
        return _fallback_history()


# ─── Fallback para desenvolvimento sem credenciais GEE ────────────────────────

def _fallback_ndvi() -> dict:
    """Dados simulados realistas para desenvolvimento local sem GEE."""
    rng = np.random.default_rng(42)
    pixels = np.concatenate([
        rng.normal(0.68, 0.08, 3200),   # cluster saudável
        rng.normal(0.42, 0.07, 900),    # cluster moderado
        rng.normal(0.24, 0.06, 400),    # cluster estressado
        rng.normal(0.10, 0.05, 150),    # solo exposto
    ])
    pixels = np.clip(pixels, -1, 1)
    return {
        "ndvi_medio":            float(np.mean(pixels)),
        "ndvi_std":              float(np.std(pixels)),
        "ndvi_min":              float(np.min(pixels)),
        "ndvi_max":              float(np.max(pixels)),
        "n_pixels":              len(pixels),
        "cobertura_nuvens_pct":  4.2,
        "data_imagem":           date.today() - timedelta(days=2),
        "pixels_array":          pixels,
        "fonte":                 "fallback_dev",
    }


def _fallback_history() -> list[dict]:
    from datetime import date
    series = [
        {"data": date(2025,1,15), "ndvi_medio": 0.31, "ndvi_std": 0.09, "cobertura_nuvens_pct": 5.1},
        {"data": date(2025,2,10), "ndvi_medio": 0.78, "ndvi_std": 0.07, "cobertura_nuvens_pct": 2.3},
        {"data": date(2025,2,28), "ndvi_medio": 0.74, "ndvi_std": 0.08, "cobertura_nuvens_pct": 8.0},
        {"data": date(2025,3,18), "ndvi_medio": 0.68, "ndvi_std": 0.09, "cobertura_nuvens_pct": 3.7},
        {"data": date(2025,4,5),  "ndvi_medio": 0.62, "ndvi_std": 0.11, "cobertura_nuvens_pct": 4.2},
    ]
    return series
