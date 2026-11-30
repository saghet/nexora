"""Phase 7 verification tests for NEXORA AI (providers, citation audit, sector classifier, live grounded analysis)."""
from httpx import ASGITransport, AsyncClient
import pytest

from app.main import app
from app.modules.ai.service import classify_contract_objects, validate_citations


def test_citation_audit_detects_verified_and_hallucinated_citations():
    catalog = [{"id": "E1"}, {"id": "E2"}, {"id": "E3"}]
    audit = validate_citations("Hecho confirmado [E1] y [E2], pero cita inventada [E99].", catalog)
    assert audit["verified_citations"] == ["E1", "E2"]
    assert audit["unverified_citations"] == ["E99"]


def test_contract_object_classifier():
    contracts = [
        {"contract_id": "1", "object_description": "Desarrollo de software en la nube", "contract_value_cop": "100000000"},
        {"contract_id": "2", "object_description": "Mantenimiento vial y obra civil", "contract_value_cop": "250000000"},
    ]
    res = classify_contract_objects(contracts)
    sectors = {r["sector"]: r["count"] for r in res}
    assert sectors["Tecnología, Software y TIC"] == 1
    assert sectors["Infraestructura y Obra Civil"] == 1


@pytest.mark.asyncio
async def test_ai_providers_and_live_grounded_analysis():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Providers registry
        r_prov = await client.get("/api/v1/ai/providers")
        assert r_prov.status_code == 200
        ids = {p["id"] for p in r_prov.json()["providers"]}
        assert {"deterministic", "ollama", "deepseek", "openai", "gemini"}.issubset(ids)

        # 2. Live grounded executive summary (deterministic mode, zero hallucinated citations)
        r_an = await client.post(
            "/api/v1/ai/analyze",
            json={
                "document": "899999068",
                "task_type": "executive_summary",
                "provider": "deterministic",
            },
        )
        assert r_an.status_code == 200
        body = r_an.json()
        assert body["document_normalized"] == "899999068"
        assert len(body["evidence_catalog"]) >= 4
        assert len(body["citation_audit"]["verified_citations"]) >= 4
        assert body["citation_audit"]["unverified_citations"] == []

        # 3. Unconfigured external provider returns honest 503 (never fakes an AI response)
        r_unconf = await client.post(
            "/api/v1/ai/analyze",
            json={
                "document": "899999068",
                "task_type": "executive_summary",
                "provider": "deepseek",
            },
        )
        assert r_unconf.status_code == 503
        assert "API key" in r_unconf.json()["detail"]
