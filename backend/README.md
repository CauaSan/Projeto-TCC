# 🌾 PIP-AGRO — Backend

**Sistema inteligente de monitoramento agrícola**
TCC — Universidade de Marília (UNIMARÍLIA) · 2025

---

## 🗂️ Estrutura do Projeto

```
pipagro/
├── app/
│   ├── main.py                  # Entrada FastAPI
│   ├── core/
│   │   └── config.py            # Configurações / variáveis de ambiente
│   ├── models/
│   │   └── schemas.py           # Pydantic schemas (request/response)
│   ├── routers/
│   │   ├── status.py            # GET /api/v1/status
│   │   ├── ndvi.py              # GET /api/v1/ndvi/atual
│   │   ├── ia.py                # GET /api/v1/ia/diagnostico
│   │   ├── historico.py         # GET /api/v1/historico
│   │   └── clima.py             # GET /api/v1/clima/previsao
│   └── services/
│       ├── gee_service.py       # Google Earth Engine + Sentinel-2
│       ├── ia_service.py        # KMeans + Z-score + Heurísticas
│       └── clima_service.py     # Open-Meteo API
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Instalação

### 1. Pré-requisitos
- Python 3.11+
- Conta Google Earth Engine aprovada: https://earthengine.google.com/signup

### 2. Instalar dependências
```bash
pip install -r requirements.txt
```

### 3. Configurar credenciais GEE

**Opção A — Service Account (recomendado para produção):**
```bash
cp .env.example .env
# Edite .env com seu service account e caminho do JSON
```

**Opção B — Autenticação interativa (desenvolvimento):**
```bash
earthengine authenticate
# Siga as instruções no navegador
```

### 4. Rodar o servidor
```bash
uvicorn app.main:app --reload --port 8000
```

Acesse: http://localhost:8000/docs

---

## 📡 Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/v1/status` | Status geral do sistema |
| GET | `/api/v1/ndvi/atual?days_back=30` | NDVI atual via Sentinel-2 |
| GET | `/api/v1/ia/diagnostico` | Diagnóstico KMeans + Z-score |
| GET | `/api/v1/historico?n_imagens=8` | Série temporal NDVI |
| GET | `/api/v1/clima/previsao` | Previsão 7 dias + impacto agrícola |

---

## 🤖 Pipeline de IA

```
Pixels NDVI (Sentinel-2)
        │
        ├─► Z-score (σ=2) → detecta pixels anômalos
        │
        ├─► KMeans (k=4)  → clusteriza zonas por NDVI
        │
        └─► Heurísticas   → classifica problema por limiar
                │
                └─► Diagnóstico + Recomendação + Índice de Risco
```

### Limiares heurísticos NDVI:
| NDVI | Problema | Risco |
|------|----------|-------|
| < 0.10 | Solo exposto | CRÍTICO |
| 0.10–0.20 | Falha de plantio | CRÍTICO |
| 0.20–0.35 | Estresse hídrico | ALTO |
| 0.35–0.45 | Problema de irrigação | MODERADO |
| 0.45–0.55 | Falta de defensivos | MODERADO |
| ≥ 0.55 | Saudável | BAIXO |

---

## 🛰️ Dados

- **Satélite:** Sentinel-2 L2A (Harmonizado)
- **Resolução:** 10 metros/pixel
- **Bandas:** B8 (NIR) e B4 (Red)
- **Fórmula NDVI:** `(B8 - B4) / (B8 + B4)`
- **Filtro de nuvens:** banda SCL (valores 8, 9, 10 mascarados)
- **Área:** Fazenda Experimental UNIMARÍLIA — 48,3 ha — Marília, SP

---

## 🌦️ Clima

API Open-Meteo (gratuita, sem chave):
- Previsão 7 dias
- Temperatura, precipitação, umidade, vento
- Análise automática de impacto na lavoura
- Sugestão de janela ideal para irrigação

---

## 📝 Exemplo de resposta — `/api/v1/ia/diagnostico`

```json
{
  "diagnosticos": [
    {
      "tipo": "ESTRESSE_HIDRICO",
      "nivel_risco": "ALTO",
      "confianca": 0.85,
      "area_afetada_ha": 4.2,
      "zonas_afetadas": ["N-3", "O-2"],
      "descricao": "Cluster 1: estresse hídrico severo. NDVI médio=0.28...",
      "recomendacao": "Acionar irrigação suplementar nas próximas 24–48h...",
      "metodo_deteccao": "kmeans + zscore + heuristica",
      "ndvi_referencia": 0.28
    }
  ],
  "indice_risco_geral": 42.0,
  "estado_geral": "ALERTA",
  "outliers_zscore": 127,
  "resumo_executivo": "NDVI médio=0.62. Índice de risco: 42%..."
}
```
