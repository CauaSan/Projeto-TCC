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

Como rodar o projeto

python -m pip install -r requirements.txt

python auth.py

python -m uvicorn app.main:app --reload

python -m http.server 3000

http://localhost:3000
