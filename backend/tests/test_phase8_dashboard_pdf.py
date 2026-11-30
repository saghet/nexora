"""Phase 8 verification tests: Executive Dashboard SODA GROUP BY + Profile 360 PDF binary export."""
from httpx import ASGITransport, AsyncClient
import pytest

from app.main import app


@pytest.mark.asyncio
async def test_live_dashboard_overview_with_filters():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(
            "/api/v1/dashboard/overview",
            params={"year": 2026, "department": "Antioquia", "lte_200m_only": "true"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["filters"]["year"] == 2026
        assert body["filters"]["lte_200m_only"] is True
        assert body["kpis"]["total_contracts"] >= 1
        assert len(body["charts"]["contracts_by_month"]) >= 1
        assert len(body["charts"]["by_modality"]) >= 1


@pytest.mark.asyncio
async def test_live_profile360_pdf_export():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/profile360/by-document/899999068/export-pdf")
        assert r.status_code == 200
        assert r.headers["content-type"] == "application/pdf"
        assert r.content.startswith(b"%PDF-")
        assert len(r.content) > 1500
