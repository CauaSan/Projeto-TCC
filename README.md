# 🌾 PIP-AGRO — Sistema Inteligente de Monitoramento Agrícola
**TCC — Universidade de Marília (UNIMARÍLIA) · 2025**

Interface inspirada no Pip-Boy do Fallout com dados reais via Sentinel-2.

---

## 📁 Estrutura Completa do Projeto

```
PIPAGRO_TCC/
│
├── 📂 backend/                        ← API Python (FastAPI)
│   ├── app/
│   │   ├── main.py                    ← Entrada da aplicação
│   │   ├── core/
│   │   │   └── config.py              ← Configurações e polígono da fazenda
│   │   ├── models/
│   │   │   └── schemas.py             ← Schemas Pydantic (request/response)
│   │   ├── routers/
│   │   │   ├── status.py              ← GET /api/v1/status
│   │   │   ├── ndvi.py                ← GET /api/v1/ndvi/atual
│   │   │   ├── ia.py                  ← GET /api/v1/ia/diagnostico
│   │   │   ├── historico.py           ← GET /api/v1/historico
│   │   │   └── clima.py               ← GET /api/v1/clima/previsao
│   │   └── services/
│   │       ├── gee_service.py         ← Google Earth Engine + Sentinel-2
│   │       ├── ia_service.py          ← KMeans + Z-score + Heurísticas
│   │       └── clima_service.py       ← Open-Meteo API (clima)
│   ├── requirements.txt               ← Dependências Python
│   ├── .env.example                   ← Modelo de variáveis de ambiente
│   └── README.md                      ← Instruções do backend
│
└── 📂 frontend/                       ← Interface Pip-Boy
    ├── index.html                     ← Página principal (abrir no navegador)
    ├── css/
    │   └── pipboy.css                 ← Visual completo Pip-Boy
    ├── js/
    │   ├── api.js                     ← Chamadas ao backend FastAPI
    │   └── app.js                     ← Boot, tabs, mapa, gráficos, clock
    └── README.md                      ← Instruções do frontend
```

---

## 🚀 Como Rodar o Projeto

### Pré-requisito: autenticar o Google Earth Engine (só uma vez)
```bash
python -m pip install earthengine-api
python -m earthengine authenticate
```

---

### Terminal 1 — Backend (API)
```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
✅ API rodando em: `http://localhost:8000`
✅ Documentação em: `http://localhost:8000/docs`

---

### Terminal 2 — Frontend (Pip-Boy)
```bash
cd frontend
python -m http.server 3000
```
✅ Interface em: `http://localhost:3000`

---

## 📡 Endpoints da API

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/v1/status` | Status geral do sistema |
| GET | `/api/v1/ndvi/atual` | NDVI atual via Sentinel-2 |
| GET | `/api/v1/ia/diagnostico` | Diagnóstico KMeans + Z-score |
| GET | `/api/v1/historico` | Série temporal NDVI |
| GET | `/api/v1/clima/previsao` | Previsão 7 dias + impacto agrícola |

---

## 🎨 Abas do Pip-Boy

| Aba | O que mostra |
|-----|-------------|
| **STATUS** | NDVI médio, estado da plantação, zonas de monitoramento |
| **MAPA** | Mapa NDVI interativo com polígono da fazenda |
| **HISTÓRICO** | Série temporal NDVI com gráfico |
| **IA/DIAG** | Diagnóstico automático KMeans + Z-score + heurísticas |
| **CLIMA** | Previsão 7 dias + impacto na lavoura |

---

## 🤖 Pipeline de IA

```
Pixels NDVI (Sentinel-2 B8/B4)
        │
        ├─► Z-score (σ=2)  → detecta pixels anômalos
        ├─► KMeans (k=4)   → clusteriza zonas por NDVI
        └─► Heurísticas    → classifica problema por limiar NDVI
                │
                └─► Diagnóstico + Recomendação + Índice de Risco (0–100%)
```

---

## ⚠️ Sem credenciais GEE?

Sem problema! O sistema entra automaticamente em **modo fallback**
com dados realistas da fazenda UNIMARÍLIA.
O Pip-Boy funciona normalmente para apresentação e testes.

---

## 🌐 Deploy na Web (opcional)

| Parte | Serviço | Custo |
|-------|---------|-------|
| Frontend | Vercel | Gratuito |
| Backend  | Railway | Gratuito |

```bash
# Frontend → Vercel
npx vercel deploy

# Backend → Railway (conectar repositório no painel)
```
