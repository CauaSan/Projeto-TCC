"""
Serviço de Clima — Open-Meteo API (gratuita, sem chave)
Busca previsão de 7 dias para as coordenadas da fazenda UNIMARÍLIA.
Interpreta impacto agrícola de cada dia.
"""

import logging
from datetime import date, datetime
from typing import Optional
import httpx

from app.core.config import settings
from app.models.schemas import PrevisaoDia, ClimaResponse

logger = logging.getLogger("pipagro.clima")

# Códigos WMO → descrição PT-BR
WMO_CODES = {
    0: "Céu limpo", 1: "Principalmente limpo", 2: "Parcialmente nublado",
    3: "Nublado", 45: "Névoa", 48: "Névoa com geada",
    51: "Garoa leve", 53: "Garoa moderada", 55: "Garoa intensa",
    61: "Chuva leve", 63: "Chuva moderada", 65: "Chuva forte",
    71: "Neve leve", 73: "Neve moderada", 75: "Neve forte",
    80: "Pancadas leves", 81: "Pancadas moderadas", 82: "Pancadas fortes",
    95: "Tempestade", 96: "Tempestade com granizo", 99: "Tempestade severa",
}


def _impacto_agricola(temp_max: float, precip: float, umidade: float, codigo: int) -> str:
    """Gera texto de impacto agrícola com base nas condições do dia."""
    impactos = []

    if temp_max > 35:
        impactos.append("⚠ Calor extremo — risco de escaldamento foliar")
    elif temp_max > 30:
        impactos.append("↑ Temperatura elevada — aumentar irrigação")

    if precip > 20:
        impactos.append("⚠ Precipitação intensa — risco de lixiviação")
    elif precip > 5:
        impactos.append("✓ Precipitação adequada — reduzir irrigação")
    elif precip == 0 and temp_max > 28:
        impactos.append("⚠ Sem chuva + calor — manter irrigação")

    if umidade < 40:
        impactos.append("⚠ Baixa umidade — estresse transpirativo")
    elif umidade > 85:
        impactos.append("⚠ Alta umidade — risco de doenças fúngicas")

    if codigo in (95, 96, 99):
        impactos.append("✖ Tempestade — não aplicar defensivos")

    return " | ".join(impactos) if impactos else "✓ Condições favoráveis à lavoura"


async def buscar_previsao() -> ClimaResponse:
    """
    Faz chamada à Open-Meteo API e retorna previsão de 7 dias
    com análise de impacto agrícola.
    """
    url = f"{settings.METEO_BASE_URL}/forecast"
    params = {
        "latitude":              settings.FARM_LAT,
        "longitude":             settings.FARM_LON,
        "daily":                 [
            "temperature_2m_max",
            "temperature_2m_min",
            "temperature_2m_mean",
            "precipitation_sum",
            "relative_humidity_2m_mean",
            "windspeed_10m_max",
            "weathercode",
        ],
        "timezone":              "America/Sao_Paulo",
        "forecast_days":         7,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        daily = data["daily"]
        previsao: list[PrevisaoDia] = []

        for i in range(len(daily["time"])):
            temp_max = daily["temperature_2m_max"][i] or 0.0
            temp_min = daily["temperature_2m_min"][i] or 0.0
            temp_med = daily["temperature_2m_mean"][i] or round((temp_max + temp_min) / 2, 1)
            precip   = daily["precipitation_sum"][i] or 0.0
            umidade  = daily["relative_humidity_2m_mean"][i] or 60.0
            vento    = daily["windspeed_10m_max"][i] or 0.0
            codigo   = int(daily["weathercode"][i] or 0)

            previsao.append(PrevisaoDia(
                data=date.fromisoformat(daily["time"][i]),
                temperatura_max=temp_max,
                temperatura_min=temp_min,
                temperatura_media=temp_med,
                precipitacao_mm=precip,
                umidade_relativa_pct=umidade,
                velocidade_vento_kmh=vento,
                codigo_weather=codigo,
                descricao=WMO_CODES.get(codigo, "Desconhecido"),
                impacto_lavoura=_impacto_agricola(temp_max, precip, umidade, codigo),
            ))

        precip_7d  = sum(p.precipitacao_mm for p in previsao)
        temp_med_7d = round(sum(p.temperatura_media for p in previsao) / len(previsao), 1)

        # Janela ideal de irrigação: dia com menor temperatura e sem chuva
        janela = None
        for p in previsao:
            if p.precipitacao_mm == 0 and p.temperatura_min < 22:
                janela = f"{p.data.strftime('%d/%m')} · madrugada 04–06h (menor evapotranspiração)"
                break

        # Alerta climático
        alerta = None
        for p in previsao:
            if p.codigo_weather >= 95:
                alerta = f"Tempestade prevista para {p.data.strftime('%d/%m')} — suspender aplicações."
                break
            if p.precipitacao_mm > 30:
                alerta = f"Chuva intensa ({p.precipitacao_mm:.0f}mm) em {p.data.strftime('%d/%m')} — risco de lixiviação."
                break

        return ClimaResponse(
            lat=settings.FARM_LAT,
            lon=settings.FARM_LON,
            localidade="Marília, SP — Fazenda Experimental UNIMARÍLIA",
            fuso="America/Sao_Paulo",
            previsao=previsao,
            precipitacao_acumulada_7d=round(precip_7d, 1),
            temp_media_7d=temp_med_7d,
            janela_irrigacao=janela,
            alerta_climatico=alerta,
        )

    except httpx.HTTPError as exc:
        logger.error(f"Erro ao buscar clima: {exc}")
        return _fallback_clima()


def _fallback_clima() -> ClimaResponse:
    """Dados simulados se a API climática estiver indisponível."""
    from datetime import timedelta
    hoje = date.today()
    previsao = []
    temps = [29, 27, 24, 26, 28, 30, 27]
    precips = [0, 0, 14, 0, 0, 0, 3]
    codigos = [0, 2, 61, 1, 0, 0, 80]

    for i in range(7):
        t = temps[i]; p = precips[i]; c = codigos[i]
        previsao.append(PrevisaoDia(
            data=hoje + timedelta(days=i),
            temperatura_max=t+2, temperatura_min=t-5, temperatura_media=float(t),
            precipitacao_mm=float(p), umidade_relativa_pct=65.0,
            velocidade_vento_kmh=12.0, codigo_weather=c,
            descricao=WMO_CODES.get(c, "Variável"),
            impacto_lavoura=_impacto_agricola(float(t+2), float(p), 65.0, c),
        ))

    return ClimaResponse(
        lat=settings.FARM_LAT, lon=settings.FARM_LON,
        localidade="Marília, SP — Fazenda Experimental UNIMARÍLIA (offline)",
        fuso="America/Sao_Paulo", previsao=previsao,
        precipitacao_acumulada_7d=17.0, temp_media_7d=27.4,
        janela_irrigacao="Amanhã · 05–07h",
        alerta_climatico=None,
    )
