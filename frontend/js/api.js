/**
 * PIP-AGRO — api.js
 * Centraliza todas as chamadas ao backend FastAPI
 * TCC UNIMARÍLIA 2025
 */

const API_BASE = 'http://localhost:8000/api/v1';

// ── Utilitário de fetch com tratamento de erro ─────────────────────────────
async function apiFetch(endpoint) {
  try {
    const res = await fetch(`${API_BASE}${endpoint}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`[PIP-AGRO API] Falha em ${endpoint}:`, err.message);
    return null;
  }
}

// ── Endpoints ──────────────────────────────────────────────────────────────

/** GET /api/v1/status */
async function fetchStatus() {
  return await apiFetch('/status');
}

/** GET /api/v1/ndvi/atual */
async function fetchNDVI(daysBack = 30) {
  return await apiFetch(`/ndvi/atual?days_back=${daysBack}`);
}

/** GET /api/v1/ia/diagnostico */
async function fetchDiagnostico() {
  return await apiFetch('/ia/diagnostico');
}

/** GET /api/v1/historico */
async function fetchHistorico(nImagens = 8) {
  return await apiFetch(`/historico?n_imagens=${nImagens}`);
}

/** GET /api/v1/clima/previsao */
async function fetchClima() {
  return await apiFetch('/clima/previsao');
}

// Exporta para uso global
window.PipAPI = { fetchStatus, fetchNDVI, fetchDiagnostico, fetchHistorico, fetchClima };
