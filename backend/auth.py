"""
auth.py — Autenticação Google Earth Engine
TCC UNIMARÍLIA 2025 — PIP-AGRO

Execute este arquivo UMA VEZ antes de rodar o backend:
    python auth.py
"""

import sys

# ── Verifica se earthengine-api está instalado ────────────────────────────────
try:
    import ee
except ImportError:
    print("❌ earthengine-api não instalado!")
    print("   Rode primeiro: python -m pip install earthengine-api")
    sys.exit(1)

# ── Configuração do projeto ───────────────────────────────────────────────────
PROJECT_ID = "projetofacul-494417"

# ── Autenticação ──────────────────────────────────────────────────────────────
print("=" * 55)
print("  PIP-AGRO — Autenticação Google Earth Engine")
print("=" * 55)
print(f"\n📡 Project ID: {PROJECT_ID}")
print("\n🔐 Iniciando autenticação...")
print("   (Abrirá o navegador para login com sua conta Google)\n")

try:
    ee.Authenticate()
except Exception as e:
    print(f"\n❌ Erro na autenticação: {e}")
    sys.exit(1)

# ── Testa a conexão com o projeto ─────────────────────────────────────────────
print("\n🔄 Testando conexão com o projeto GEE...")

try:
    ee.Initialize(project=PROJECT_ID)

    # Teste rápido: busca uma imagem Sentinel-2 na área da fazenda
    test_point = ee.Geometry.Point([-49.981, -22.247])
    test_img = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(test_point)
        .filterDate("2025-01-01", "2025-12-31")
        .first()
    )
    date_info = test_img.get("system:time_start").getInfo()

    print(f"✅ Conexão OK! Sentinel-2 encontrado para a fazenda.")
    print(f"   Última imagem disponível: {date_info}")

except Exception as e:
    print(f"\n⚠️  Autenticado, mas erro ao testar conexão: {e}")
    print("   Verifique se o projeto GEE está ativo em:")
    print("   https://console.cloud.google.com/apis/library/earthengine.googleapis.com")

# ── Instruções finais ─────────────────────────────────────────────────────────
print("\n" + "=" * 55)
print("  ✅ Autenticação concluída com sucesso!")
print("=" * 55)
print(f"\n  Project ID : {PROJECT_ID}")
print("  Satélite   : Sentinel-2 L2A")
print("  Fazenda    : UNIMARÍLIA — 48.3 ha")
print("\n  Agora rode o backend:")
print("  → python -m uvicorn app.main:app --reload")
print("\n  E o frontend (outro terminal):")
print("  → python -m http.server 3000")
print("     Acesse: http://localhost:3000")
print("=" * 55)
