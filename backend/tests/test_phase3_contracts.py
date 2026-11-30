"""Phase 3 verification tests for NEXORA CONTRACTS (unit + live SECOP integration + CSV/Excel export)."""
from decimal import Decimal
import io

from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook
import pytest

from app.connectors.colombia.secop_contracts import (
    SECOP2_CONTRACTS_SELECT,
    THRESHOLD_200M_COP,
    deduplicate_contracts,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.main import app
from app.modules.contracts.service import apply_contract_filters


def test_ley_1581_minimization_excludes_bank_fields():
    """Ensure bank account fields are never requested from SECOP II."""
    for forbidden in ("n_mero_de_cuenta", "nombre_del_banco", "tipo_de_cuenta"):
        assert forbidden not in SECOP2_CONTRACTS_SELECT


def test_deduplication_and_200m_filter():
    s2 = [
        {
            "contract_id": "CO1.PCCNTR.1001",
            "reference": "CTR-001",
            "source_system": "SECOP_II",
            "contract_value_cop": Decimal("150000000.00"),
            "signed_at": "2025-05-01",
            "signed_year": 2025,
        },
        {
            "contract_id": "CO1.PCCNTR.1002",
            "reference": "CTR-002",
            "source_system": "SECOP_II",
            "contract_value_cop": Decimal("450000000.00"),
            "signed_at": "2025-06-01",
            "signed_year": 2025,
        },
    ]
    integrated = [
        {
            "contract_id": "CTR-001",  # duplicate of s2 reference
            "reference": "CTR-001",
            "source_system": "SECOP_II",
            "contract_value_cop": Decimal("150000000.00"),
            "signed_at": "2025-05-01",
            "signed_year": 2025,
        },
        {
            "contract_id": "19-12-9999",
            "reference": "S1-009",
            "source_system": "SECOP_I",
            "contract_value_cop": Decimal("200000000.00"),  # exact boundary <= 200M
            "signed_at": "2019-03-10",
            "signed_year": 2019,
        },
    ]

    merged = deduplicate_contracts(s2, integrated)
    assert len(merged) == 3

    lte_only = apply_contract_filters(merged, lte_200m_only=True)
    assert len(lte_only) == 2
    assert all(c["contract_value_cop"] <= THRESHOLD_200M_COP for c in lte_only)

    custom_max = apply_contract_filters(merged, max_value_cop=Decimal("160000000"))
    assert len(custom_max) == 1
    assert custom_max[0]["contract_id"] == "CO1.PCCNTR.1001"


@pytest.mark.asyncio
async def test_live_contracts_search_and_exports():
    """Fetch a real contractor document from SECOP II and test search + CSV + XLSX end-to-end."""
    socrata = SocrataClient()
    sample = await socrata.query(
        dataset_id=COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
        select="documento_proveedor",
        where="documento_proveedor IS NOT NULL AND documento_proveedor != 'No Definido'",
        limit=1,
    )
    assert sample, "Expected at least 1 real row from jbjy-vk9h"
    real_doc = sample[0]["documento_proveedor"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Live search
        r = await client.get("/api/v1/contracts/search", params={"document": real_doc, "include_secop1": "false"})
        assert r.status_code == 200
        body = r.json()
        assert body["match_policy"] == "EXACT_NORMALIZED_DOCUMENT_ONLY"
        assert body["summary"]["total_contracts"] >= 1
        assert len(body["contracts"]) >= 1

        # 2. Live CSV export
        r_csv = await client.get(
            "/api/v1/contracts/export",
            params={"document": real_doc, "format": "csv", "include_secop1": "false"},
        )
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers["content-type"]
        assert "Entidad Contratante" in r_csv.text

        # 3. Live Excel (.xlsx) export
        r_xlsx = await client.get(
            "/api/v1/contracts/export",
            params={"document": real_doc, "format": "xlsx", "include_secop1": "false"},
        )
        assert r_xlsx.status_code == 200
        wb = load_workbook(io.BytesIO(r_xlsx.content))
        assert wb.sheetnames == ["Resumen", "Contratos", "Adiciones"]
        assert wb["Contratos"].max_row >= 2
