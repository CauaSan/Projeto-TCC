"""
PIP-AGRO Backend — FastAPI
TCC UNIMARÍLIA 2025

Sistema inteligente de monitoramento agrícola com análise NDVI via Sentinel-2
e diagnóstico por IA (KMeans + Z-score + Heurísticas).
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.routers import ndvi, ia, clima, historico, status
from app.core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger("pipagro")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🛰️  PIP-AGRO iniciando — conectando ao Sentinel-2 via GEE...")
    yield
    logger.info("PIP-AGRO encerrado.")


app = FastAPI(
    title="PIP-AGRO API",
    description="Backend do sistema inteligente de monitoramento agrícola — TCC UNIMARÍLIA",
    version="2.4.1",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(status.router,    prefix="/api/v1/status",    tags=["Status"])
app.include_router(ndvi.router,      prefix="/api/v1/ndvi",      tags=["NDVI"])
app.include_router(ia.router,        prefix="/api/v1/ia",        tags=["IA / Diagnóstico"])
app.include_router(historico.router, prefix="/api/v1/historico", tags=["Histórico"])
app.include_router(clima.router,     prefix="/api/v1/clima",     tags=["Clima"])


@app.get("/", tags=["Root"])
def root():
    return {
        "sistema": "PIP-AGRO",
        "versao": "2.4.1",
        "status": "online",
        "instituicao": "UNIMARÍLIA",
        "satelite": "Sentinel-2 L2A",
    }
