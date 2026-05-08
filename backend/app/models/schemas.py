"""
Modelos Pydantic — schemas de request/response da API PIP-AGRO
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime
from enum import Enum


# ─── Enums ────────────────────────────────────────────────────────────────────

class EstadoPlantacao(str, Enum):
    SAUDAVEL   = "SAUDÁVEL"
    ALERTA     = "ALERTA"
    CRITICO    = "CRÍTICO"
    SEM_DADOS  = "SEM_DADOS"


class TipoProblema(str, Enum):
    FALHA_PLANTIO    = "FALHA_DE_PLANTIO"
    IRRIGACAO        = "PROBLEMA_IRRIGACAO"
    DEFENSIVOS       = "FALTA_DEFENSIVOS"
    PRAGAS           = "PRAGAS"
    ESTRESSE_HIDRICO = "ESTRESSE_HIDRICO"
    RELEVO           = "PROBLEMA_RELEVO"
    POS_COLHEITA     = "POS_COLHEITA"
    SOLO_EXPOSTO     = "SOLO_EXPOSTO"
    SAUDAVEL         = "SAUDAVEL"


class NivelRisco(str, Enum):
    BAIXO    = "BAIXO"
    MODERADO = "MODERADO"
    ALTO     = "ALTO"
    CRITICO  = "CRITICO"


# ─── NDVI ─────────────────────────────────────────────────────────────────────

class ZonaInfo(BaseModel):
    zona_id: str
    ndvi_medio: float = Field(..., ge=-1, le=1)
    ndvi_min: float
    ndvi_max: float
    ndvi_std: float
    pixels_total: int
    pixels_anomalos: int           # z-score > threshold
    cluster_kmeans: int
    estado: EstadoPlantacao
    problema_detectado: Optional[TipoProblema] = None

class NDVIResponse(BaseModel):
    data_imagem: date
    satelite: str = "Sentinel-2 L2A"
    banda_nir: str = "B8"
    banda_red: str = "B4"
    cobertura_nuvens_pct: float
    ndvi_medio: float
    ndvi_std: float
    ndvi_min: float
    ndvi_max: float
    area_hectares: float
    n_pixels: int
    zonas: list[ZonaInfo]
    geojson_url: Optional[str] = None
    processado_em: datetime


# ─── IA / Diagnóstico ─────────────────────────────────────────────────────────

class Diagnostico(BaseModel):
    tipo: TipoProblema
    nivel_risco: NivelRisco
    confianca: float = Field(..., ge=0, le=1, description="0–1")
    area_afetada_ha: float
    zonas_afetadas: list[str]
    descricao: str
    recomendacao: str
    metodo_deteccao: str           # "heuristica", "zscore", "kmeans", "random_forest"
    ndvi_referencia: float

class IAResponse(BaseModel):
    diagnosticos: list[Diagnostico]
    indice_risco_geral: float = Field(..., ge=0, le=100)
    estado_geral: EstadoPlantacao
    clusters_kmeans: list[dict]    # centróides e tamanhos
    outliers_zscore: int           # total de pixels anômalos
    resumo_executivo: str
    processado_em: datetime


# ─── Histórico ────────────────────────────────────────────────────────────────

class PontoHistorico(BaseModel):
    data: date
    ndvi_medio: float
    ndvi_std: float
    cobertura_nuvens_pct: float
    estado: EstadoPlantacao
    satelite: str

class HistoricoResponse(BaseModel):
    periodo_inicio: date
    periodo_fim: date
    n_imagens: int
    serie: list[PontoHistorico]
    tendencia: str                 # "crescente", "decrescente", "estavel"
    variacao_total: float          # diferença ndvi inicio->fim


# ─── Clima ────────────────────────────────────────────────────────────────────

class PrevisaoDia(BaseModel):
    data: date
    temperatura_max: float
    temperatura_min: float
    temperatura_media: float
    precipitacao_mm: float
    umidade_relativa_pct: float
    velocidade_vento_kmh: float
    codigo_weather: int
    descricao: str
    impacto_lavoura: str

class ClimaResponse(BaseModel):
    lat: float
    lon: float
    localidade: str
    fuso: str
    previsao: list[PrevisaoDia]
    precipitacao_acumulada_7d: float
    temp_media_7d: float
    janela_irrigacao: Optional[str]
    alerta_climatico: Optional[str]


# ─── Status geral ─────────────────────────────────────────────────────────────

class StatusResponse(BaseModel):
    sistema: str = "PIP-AGRO"
    versao: str = "2.4.1"
    satelite_conectado: bool
    ultima_imagem: Optional[date]
    ndvi_atual: Optional[float]
    estado_plantacao: EstadoPlantacao
    alertas_ativos: int
    area_monitorada_ha: float
    timestamp: datetime
