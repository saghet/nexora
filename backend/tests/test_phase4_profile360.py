"""Phase 4 verification tests for NEXORA PROFILE 360."""
from httpx import ASGITransport, AsyncClient
import pytest

from app.connectors.colombia.profile360_sources import (
    filter_exact_siri_matches,
    is_document_query,
)
from app.main import app


def test_document_vs_name_detection():
    assert is_document_query("899999068") is True
    assert is_document_query("900.123.456-7") is True
    assert is_document_query("ECOPETROL S.A.") is False
    assert is_document_query("Juan Pérez") is False


def test_siri_exact_match_handles_trailing_spaces_without_prefix_false_positives():
    raw_rows = [
        {"numero_siri": "1", "numero_identificacion": "7534386        ", "sanciones": "MULTA"},
        {"numero_siri": "2", "numero_identificacion": "75343861       ", "sanciones": "DESTITUCION"},
    ]
    matched = filter_exact_siri_matches(raw_rows, "7534386")
    assert len(matched) == 1
    assert matched[0]["numero_siri"] == "1"


@pytest.mark.asyncio
async def test_live_profile360_resolve_and_ecopetrol():
    """Verify real live resolution & Profile 360 consolidation for NIT 899999068 (ECOPETROL S.A.)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Name query returns NOMINAL_MATCH_UNVERIFIED candidates (never auto-merges)
        r_nom = await client.get("/api/v1/profile360/resolve", params={"query": "ECOPETROL"})
        assert r_nom.status_code == 200
        nom = r_nom.json()
        assert nom["mode"] == "NOMINAL_CANDIDATES"
        assert nom["match_policy"] == "NOMINAL_MATCH_UNVERIFIED"
        assert len(nom["candidates"]) >= 1

        # 2. Document query resolves to exact mode
        r_doc = await client.get("/api/v1/profile360/resolve", params={"query": "899.999.068-1"})
        assert r_doc.status_code == 200
        assert r_doc.json()["mode"] == "DOCUMENT"
        assert r_doc.json()["document_normalized"] == "899999068"

        # 3. Full live 360 consolidation for 899999068
        r_360 = await client.get("/api/v1/profile360/by-document/899999068")
        assert r_360.status_code == 200
        p = r_360.json()
        assert p["match_policy"] == "EXACT_NORMALIZED_DOCUMENT_ONLY"
        assert p["identification"]["document_normalized"] == "899999068"
        assert "ECOPETROL" in p["identification"]["primary_name"].upper()
        assert len(p["business_info"]["supersociedades_financials"]) >= 1
        assert len(p["verifications"]["official_manual_portals"]) == 4
        assert p["analysis"]["engine_mode"] == "DETERMINISTIC_VERIFIED"
        assert len(p["analysis"]["highlights"]) >= 1
