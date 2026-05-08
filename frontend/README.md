# 🎮 PIP-AGRO — Frontend

Interface Pip-Boy para o sistema de monitoramento agrícola.
TCC UNIMARÍLIA 2025

---

## 📁 Estrutura

```
pipagro-frontend/
├── index.html        ← Página principal (abrir no navegador)
├── css/
│   └── pipboy.css    ← Todo o visual Pip-Boy
└── js/
    ├── api.js        ← Chamadas ao backend FastAPI
    └── app.js        ← Lógica: boot, tabs, gráficos, mapa
```

---

## 🚀 Como rodar

### Opção 1 — Direto no navegador (mais simples)
Abra o arquivo `index.html` no Chrome ou Firefox.
> ⚠️ Sem o backend rodando, os dados virão do fallback local.

### Opção 2 — Com servidor local (recomendado)
```bash
# Python
python -m http.server 3000

# Node
npx serve .
```
Acesse: http://localhost:3000

---

## 🔌 Conectar ao Backend

O arquivo `js/api.js` aponta para:
```js
const API_BASE = 'http://localhost:8000/api/v1';
```

Com o backend rodando (`uvicorn app.main:app --reload`),
todos os dados virão em tempo real do Sentinel-2 + GEE.

---

## 🎨 Abas do Pip-Boy

| Aba | Dados | Endpoint |
|-----|-------|----------|
| STATUS | NDVI atual + zonas | `/status` + `/ndvi/atual` |
| MAPA | Mapa NDVI interativo | `/ndvi/atual` |
| HISTÓRICO | Série temporal | `/historico` |
| IA/DIAG | Diagnóstico KMeans | `/ia/diagnostico` |
| CLIMA | Previsão 7 dias | `/clima/previsao` |
