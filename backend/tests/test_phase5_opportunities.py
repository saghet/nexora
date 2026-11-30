"""Phase 5 verification tests for NEXORA OPPORTUNITIES (live DIVIPOLA, SECOP II processes, PAA)."""
from httpx import ASGITransport, AsyncClient
import pytest

from app.main import app


@pytest.mark.asyncio
async def test_live_departments_catalog():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/opportunities/departments")
        assert r.status_code == 200
        body = r.json()
        assert body["source_dataset"] == "vcjz-niiq"
        assert len(body["departments"]) >= 32


@pytest.mark.asyncio
async def test_live_open_processes_and_paa():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r_proc = await client.get(
            "/api/v1/opportunities/processes",
            params={"keyword": "mantenimiento", "lte_200m_only": "true", "limit": 10},
        )
        assert r_proc.status_code == 200
        p = r_proc.json()
        assert p["source"]["dataset_id"] == "p6dx-8zbt"
        assert p["summary"]["total_opportunities"] >= 1
        assert all(float(item["base_price_cop"]) <= 200_000_000 for item in p["items"])

        r_paa = await client.get(
            "/api/v1/opportunities/paa",
            params={"keyword": "software", "year": 2026, "limit": 10},
        )
        assert r_paa.status_code == 200
        paa = r_paa.json()
        assert paa["source"]["dataset_id"] == "9sue-ezhx"
        assert paa["summary"]["total_opportunities"] >= 1
