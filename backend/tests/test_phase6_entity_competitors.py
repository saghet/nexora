"""Phase 6 verification tests for NEXORA ENTITY and NEXORA COMPETITORS."""
from httpx import ASGITransport, AsyncClient
import pytest

from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.main import app


@pytest.mark.asyncio
async def test_live_entity_search_and_analysis():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r_search = await client.get("/api/v1/entities/search", params={"query": "SENA", "limit": 5})
        assert r_search.status_code == 200
        s = r_search.json()
        assert s["count"] >= 1
        nit = s["entities"][0]["entity_nit"]

        r_an = await client.get(f"/api/v1/entities/{nit}/analysis")
        assert r_an.status_code == 200
        a = r_an.json()
        assert a["entity"]["nit_normalized"] == nit
        assert "top_suppliers" in a
        assert "projected_paa" in a


@pytest.mark.asyncio
async def test_live_competitors_compare():
    socrata = SocrataClient()
    sample = await socrata.query(
        dataset_id=COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
        select="documento_proveedor",
        where="documento_proveedor IS NOT NULL AND documento_proveedor != 'No Definido'",
        limit=10,
    )
    docs = list(dict.fromkeys(r["documento_proveedor"] for r in sample if r.get("documento_proveedor")))[:2]
    assert len(docs) == 2

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/v1/competitors/compare", json={"documents": docs})
        assert r.status_code == 200
        body = r.json()
        assert body["match_policy"] == "EXACT_NORMALIZED_DOCUMENT_ONLY"
        assert body["compared_count"] == 2
        assert len(body["competitors"]) == 2
        assert "shared_entities" in body
