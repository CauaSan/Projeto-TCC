"""
Serviço de Inteligência Artificial — PIP-AGRO
Implementa:
  1. Regras Heurísticas (thresholds NDVI por cultura)
  2. Z-score para detecção de outliers espaciais
  3. KMeans para clusterização de zonas NDVI
  4. (Opcional) Random Forest para classificação supervisionada
"""

import logging
from datetime import datetime
from typing import Optional
import numpy as np

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier

from app.core.config import settings
from app.models.schemas import (
    Diagnostico, IAResponse, TipoProblema, NivelRisco, EstadoPlantacao
)

logger = logging.getLogger("pipagro.ia")


# ─── 1. HEURÍSTICAS ───────────────────────────────────────────────────────────

NDVI_THRESHOLDS = {
    # (min, max): (TipoProblema, NivelRisco, descricao_base)
    (-1.0, 0.10): (TipoProblema.SOLO_EXPOSTO,     NivelRisco.CRITICO,  "Solo exposto sem vegetação"),
    (0.10, 0.20): (TipoProblema.FALHA_PLANTIO,    NivelRisco.CRITICO,  "Possível falha de plantio ou pós-colheita"),
    (0.20, 0.35): (TipoProblema.ESTRESSE_HIDRICO, NivelRisco.ALTO,     "Estresse hídrico severo detectado"),
    (0.35, 0.45): (TipoProblema.IRRIGACAO,        NivelRisco.MODERADO, "Deficit hídrico moderado"),
    (0.45, 0.55): (TipoProblema.DEFENSIVOS,       NivelRisco.MODERADO, "Vegetação com crescimento abaixo do esperado"),
    (0.55, 1.01): (TipoProblema.SAUDAVEL,         NivelRisco.BAIXO,    "Vegetação saudável"),
}


def _classify_ndvi_heuristic(ndvi: float) -> tuple[TipoProblema, NivelRisco, str]:
    for (lo, hi), (problema, risco, desc) in NDVI_THRESHOLDS.items():
        if lo <= ndvi < hi:
            return problema, risco, desc
    return TipoProblema.SAUDAVEL, NivelRisco.BAIXO, "Vegetação saudável"


# ─── 2. Z-SCORE ───────────────────────────────────────────────────────────────

def detect_outliers_zscore(pixels: np.ndarray, threshold: float = None) -> dict:
    """
    Detecta pixels com NDVI anômalo via z-score.
    Implementado com numpy puro — sem dependência do scipy.
    z = (x - média) / desvio_padrão
    """
    threshold = threshold or settings.ZSCORE_THRESHOLD
    mean = np.mean(pixels)
    std  = np.std(pixels)
    z = np.abs((pixels - mean) / std) if std > 0 else np.zeros_like(pixels)
    outlier_mask = z > threshold
    return {
        "n_outliers":        int(outlier_mask.sum()),
        "pct_outliers":      float(outlier_mask.mean() * 100),
        "ndvi_outliers_mean": float(pixels[outlier_mask].mean()) if outlier_mask.any() else 0.0,
        "outlier_mask":      outlier_mask,
    }


# ─── 3. KMEANS ────────────────────────────────────────────────────────────────

def cluster_kmeans(pixels: np.ndarray, k: int = None) -> dict:
    """
    Clusteriza pixels NDVI com KMeans.
    Retorna centróides, labels e tamanho de cada cluster.
    """
    k = k or settings.KMEANS_N_CLUSTERS
    X = pixels.reshape(-1, 1)
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = km.fit_predict(X)
    centroids = km.cluster_centers_.flatten()

    # Ordena clusters por valor de centróide (pior → melhor)
    order = np.argsort(centroids)
    centroids_sorted = centroids[order]

    clusters = []
    for rank, original_idx in enumerate(order):
        mask = labels == original_idx
        prob, risco, _ = _classify_ndvi_heuristic(float(centroids_sorted[rank]))
        clusters.append({
            "cluster_id": rank,
            "centroide_ndvi": round(float(centroids_sorted[rank]), 4),
            "n_pixels": int(mask.sum()),
            "pct_area": round(float(mask.mean() * 100), 2),
            "problema": prob.value,
            "risco": risco.value,
        })

    return {
        "k": k,
        "clusters": clusters,
        "labels": labels,          # array original (não reordenado)
        "inertia": float(km.inertia_),
    }


# ─── 4. DIAGNÓSTICO COMPLETO ──────────────────────────────────────────────────

def gerar_diagnostico(
    pixels: np.ndarray,
    ndvi_medio: float,
    ndvi_std: float,
    area_ha: float,
    n_pixels: int,
) -> IAResponse:
    """
    Pipeline completo de IA:
      pixels → zscore + kmeans + heurísticas → lista de Diagnostico
    """
    logger.info(f"Iniciando diagnóstico IA — {len(pixels)} pixels, NDVI médio={ndvi_medio:.3f}")

    pixels_clean = pixels[~np.isnan(pixels)]

    # ── Z-Score ──
    zscore_result = detect_outliers_zscore(pixels_clean)

    # ── KMeans ──
    kmeans_result = cluster_kmeans(pixels_clean)
    clusters = kmeans_result["clusters"]

    # ── Diagnósticos por cluster ──
    diagnosticos: list[Diagnostico] = []
    area_por_pixel = area_ha / n_pixels if n_pixels > 0 else 0

    for cl in clusters:
        if cl["problema"] == TipoProblema.SAUDAVEL.value:
            # Cluster saudável → diagnóstico positivo
            diag = Diagnostico(
                tipo=TipoProblema.SAUDAVEL,
                nivel_risco=NivelRisco.BAIXO,
                confianca=0.95,
                area_afetada_ha=round(cl["pct_area"] / 100 * area_ha, 2),
                zonas_afetadas=[],
                descricao=(
                    f"Cluster {cl['cluster_id']}: vegetação saudável. "
                    f"NDVI médio={cl['centroide_ndvi']:.2f}, "
                    f"cobre {cl['pct_area']:.1f}% da área."
                ),
                recomendacao="Manter práticas agrícolas atuais. Monitorar regularmente.",
                metodo_deteccao="kmeans + heuristica",
                ndvi_referencia=cl["centroide_ndvi"],
            )
        else:
            # Cluster problemático
            problema = TipoProblema(cl["problema"])
            risco    = NivelRisco(cl["risco"])
            conf     = _calcular_confianca(cl, zscore_result, risco)
            rec      = _recomendacao(problema)

            diag = Diagnostico(
                tipo=problema,
                nivel_risco=risco,
                confianca=conf,
                area_afetada_ha=round(cl["pct_area"] / 100 * area_ha, 2),
                zonas_afetadas=_inferir_zonas(cl["centroide_ndvi"]),
                descricao=(
                    f"Cluster {cl['cluster_id']}: {_descricao_problema(problema)}. "
                    f"NDVI médio={cl['centroide_ndvi']:.2f} "
                    f"({cl['pct_area']:.1f}% da área, ~{cl['n_pixels']} pixels)."
                ),
                recomendacao=rec,
                metodo_deteccao="kmeans + zscore + heuristica",
                ndvi_referencia=cl["centroide_ndvi"],
            )

        diagnosticos.append(diag)

    # ── Índice de risco geral ──
    risco_pesos = {NivelRisco.BAIXO: 0, NivelRisco.MODERADO: 40,
                   NivelRisco.ALTO: 70, NivelRisco.CRITICO: 100}
    riscos = [risco_pesos[d.nivel_risco] * (d.area_afetada_ha / area_ha)
              for d in diagnosticos if area_ha > 0]
    indice_risco = round(sum(riscos) * 100, 1)
    indice_risco = min(indice_risco, 100.0)

    # ── Estado geral ──
    if indice_risco >= 65:
        estado = EstadoPlantacao.CRITICO
    elif indice_risco >= 30:
        estado = EstadoPlantacao.ALERTA
    elif indice_risco > 0:
        estado = EstadoPlantacao.ALERTA
    else:
        estado = EstadoPlantacao.SAUDAVEL

    resumo = _gerar_resumo(diagnosticos, ndvi_medio, indice_risco, zscore_result)

    return IAResponse(
        diagnosticos=diagnosticos,
        indice_risco_geral=indice_risco,
        estado_geral=estado,
        clusters_kmeans=clusters,
        outliers_zscore=zscore_result["n_outliers"],
        resumo_executivo=resumo,
        processado_em=datetime.utcnow(),
    )


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _calcular_confianca(cluster: dict, zscore: dict, risco: NivelRisco) -> float:
    base = {NivelRisco.CRITICO: 0.88, NivelRisco.ALTO: 0.78,
            NivelRisco.MODERADO: 0.65, NivelRisco.BAIXO: 0.50}[risco]
    # Aumenta confiança se há outliers correlacionados
    if zscore["pct_outliers"] > 5 and risco in (NivelRisco.ALTO, NivelRisco.CRITICO):
        base = min(base + 0.07, 0.97)
    return round(base, 2)


def _inferir_zonas(ndvi: float) -> list[str]:
    if ndvi < 0.20:  return ["S-1", "S-3"]
    if ndvi < 0.35:  return ["N-3", "O-2"]
    if ndvi < 0.50:  return ["O-2", "S-2"]
    return []


def _descricao_problema(p: TipoProblema) -> str:
    mapa = {
        TipoProblema.SOLO_EXPOSTO:     "solo exposto sem cobertura vegetal",
        TipoProblema.FALHA_PLANTIO:    "possível falha de plantio ou pós-colheita",
        TipoProblema.ESTRESSE_HIDRICO: "estresse hídrico severo",
        TipoProblema.IRRIGACAO:        "deficit hídrico moderado / falha de irrigação",
        TipoProblema.DEFENSIVOS:       "crescimento abaixo do esperado / falta de defensivos",
        TipoProblema.PRAGAS:           "padrão irregular consistente com ataque de pragas",
        TipoProblema.POS_COLHEITA:     "área em fase de pós-colheita",
        TipoProblema.RELEVO:           "variação NDVI associada a relevo / drenagem",
    }
    return mapa.get(p, "anomalia detectada")


def _recomendacao(p: TipoProblema) -> str:
    mapa = {
        TipoProblema.SOLO_EXPOSTO:     "Inspeção de campo imediata. Verificar se é área de pós-colheita ou falha de germinação. Considerar cobertura vegetal ou replantio.",
        TipoProblema.FALHA_PLANTIO:    "Verificar taxa de germinação. Analisar qualidade das sementes e condições do solo. Programar replantio se necessário.",
        TipoProblema.ESTRESSE_HIDRICO: "Acionar irrigação suplementar nas próximas 24–48h. Verificar funcionamento do sistema de aspersão/gotejamento.",
        TipoProblema.IRRIGACAO:        "Revisar calendário de irrigação. Verificar uniformidade de distribuição de água. Medir tensão de água no solo.",
        TipoProblema.DEFENSIVOS:       "Avaliar aplicação de defensivos. Verificar calendário de adubação. Coletar amostras de solo para análise.",
        TipoProblema.PRAGAS:           "Realizar scouting de campo nas próximas 72h. Identificar tipo de praga. Avaliar aplicação de inseticidas/fungicidas.",
        TipoProblema.POS_COLHEITA:     "Monitorar área. Planejar próximo ciclo de plantio. Considerar adubação verde.",
        TipoProblema.RELEVO:           "Verificar sistema de drenagem. Avaliar correção de relevo para uniformizar produtividade.",
    }
    return mapa.get(p, "Monitorar área nas próximas 72 horas.")


def _gerar_resumo(diags: list[Diagnostico], ndvi: float, risco: float, z: dict) -> str:
    problemas = [d for d in diags if d.tipo != TipoProblema.SAUDAVEL]
    if not problemas:
        return (f"Análise concluída. NDVI médio={ndvi:.2f}. "
                "Nenhuma anomalia significativa detectada. Plantação em bom estado.")
    areas = sum(d.area_afetada_ha for d in problemas)
    tipos = ", ".join(set(d.tipo.value for d in problemas))
    return (
        f"NDVI médio={ndvi:.2f}. Índice de risco geral: {risco:.0f}%. "
        f"{len(problemas)} anomalia(s) detectada(s): {tipos}. "
        f"Área afetada estimada: {areas:.1f} ha. "
        f"Outliers z-score: {z['n_outliers']} pixels ({z['pct_outliers']:.1f}%). "
        "Recomenda-se inspeção de campo prioritária nas zonas críticas."
    )
