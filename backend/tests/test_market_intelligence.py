"""Verification tests for NEXORA Market Intelligence Pivot: ETL sync, Discovery Index, Override, Export, Market AI."""
import io

from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.modules.market.classifier import classify_contract_market


@pytest_asyncio.fixture
async def market_client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await engine.dispose()


def test_unspsc_and_semantic_classifier():
    c1 = classify_contract_market("V1.43211500", "Mantenimiento de computadores portátiles")
    assert c1["unspsc_segment"] == "43"
    assert c1["classification_method"] == "UNSPSC_OFFICIAL"
    assert c1["market_category"] == "Tecnología, Software y Equipos TIC"
    assert "Computadores" in (c1["recurrent_need_cluster"] or "")

    c2 = classify_contract_market(None, "Servicio de aseo y cafetería para sede administrativa")
    assert c2["classification_method"] == "SEMANTIC_RULES"
    assert "Aseo" in (c2["market_category"] or "")


@pytest.mark.asyncio
async def test_live_etl_discovery_override_export_and_market_ai(market_client: AsyncClient):
    # 1. Run real incremental ETL ingestion from SECOP II jbjy-vk9h (<= $200M COP)
    r_sync1 = await market_client.post(
        "/api/v1/market/sync",
        json={"year": 2026, "max_value_cop": 200000000, "max_records": 80, "sync_mode": "INCREMENTAL"},
    )
    assert r_sync1.status_code == 200
    s1 = r_sync1.json()
    assert s1["status"] == "COMPLETED"
    assert s1["records_fetched"] >= 50
    assert s1["records_inserted"] >= 50

    # 2. Second identical sync must deduplicate cleanly
    r_sync2 = await market_client.post(
        "/api/v1/market/sync",
        json={"year": 2026, "max_value_cop": 200000000, "max_records": 50, "sync_mode": "INCREMENTAL"},
    )
    assert r_sync2.status_code == 200
    assert r_sync2.json()["records_skipped_duplicates"] >= 40

    # 3. Verify ETL sync runs log
    r_runs = await market_client.get("/api/v1/market/sync-runs")
    assert r_runs.status_code == 200
    assert len(r_runs.json()["runs"]) == 2

    # 4. Run Market Discovery over persisted DB records
    r_disc = await market_client.get("/api/v1/market/discovery", params={"year": 2026, "max_value_cop": 200000000})
    assert r_disc.status_code == 200
    disc = r_disc.json()
    assert disc["meta"]["data_origin"] == "DATABASE_ETL"
    assert disc["analytics"]["kpis"]["total_contracts_analyzed"] >= 50
    assert disc["discovery"]["niches_count"] >= 1
    first_niche = disc["discovery"]["niches"][0]
    assert 0 <= first_niche["opportunity_index"] <= 100
    assert len(first_niche["risks_and_limitations"]) >= 1

    # 5. Explorer + User Category Override preserving original description
    r_exp = await market_client.get("/api/v1/market/explorer", params={"year": 2026, "limit": 5})
    assert r_exp.status_code == 200
    contract_uuid = r_exp.json()["contracts"][0]["id"]
    r_ovr = await market_client.patch(
        f"/api/v1/market/contracts/{contract_uuid}/category",
        json={"market_category_override": "Categoría Validada Manualmente"},
    )
    assert r_ovr.status_code == 200
    assert r_ovr.json()["market_category_override"] == "Categoría Validada Manualmente"

    # 6. Export niches to real Excel (.xlsx)
    r_xlsx = await market_client.get("/api/v1/market/export", params={"year": 2026, "format": "xlsx"})
    assert r_xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(r_xlsx.content))
    assert "Nichos_Detectados" in wb.sheetnames
    assert wb["Nichos_Detectados"].max_row >= 2

    # 7. Market AI Analyst natural-language question with verified [M#] citations
    r_ai = await market_client.post(
        "/api/v1/ai/market-question",
        json={
            "question": "¿Qué servicios tienen mayor demanda por debajo de $200 millones?",
            "year": 2026,
            "max_value_cop": 200000000,
            "provider": "deterministic",
        },
    )
    assert r_ai.status_code == 200
    ai = r_ai.json()
    assert len(ai["citation_audit"]["verified_citations"]) >= 3
    assert ai["citation_audit"]["unverified_citations"] == []
