"""NEXORA COMPETITORS — Side-by-side supplier/contractor comparison & shared entities detection."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List

from app.connectors.base import normalize_document_number
from app.connectors.colombia.secop_contracts import SecopContractsConnector
from app.modules.contracts.service import build_contracts_response


async def compare_competitors(documents: List[str]) -> Dict[str, Any]:
    """Compare 2 to 5 contractors strictly by normalized Cédula/NIT."""
    generated_at = datetime.now(timezone.utc).isoformat()
    clean_docs = list(
        dict.fromkeys(
            normalize_document_number(d, strip_nit_dv=True)
            for d in documents
            if normalize_document_number(d, strip_nit_dv=True)
        )
    )[:5]

    conn = SecopContractsConnector()
    tasks = [
        conn.search_by_document(doc, include_secop1=True, include_additions=False, limit_per_source=200)
        for doc in clean_docs
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    competitors_out: List[Dict[str, Any]] = []
    # entity_name -> { doc -> {"count": int, "value": Decimal} }
    entity_matrix: Dict[str, Dict[str, Dict[str, Any]]] = {}

    for doc, res in zip(clean_docs, results):
        if isinstance(res, Exception):
            contracts, sources = [], []
        else:
            contracts, sources = res

        bundle = build_contracts_response(
            document=doc,
            all_contracts=contracts,
            filtered_contracts=contracts,
            sources_meta=sources,
        )
        display_name = (
            bundle["contractor_names_observed"][0]
            if bundle["contractor_names_observed"]
            else f"Documento {doc}"
        )

        for c in contracts:
            ent = (c.get("entity_name") or "").strip()
            if not ent:
                continue
            cell = entity_matrix.setdefault(ent, {}).setdefault(
                doc, {"count": 0, "total_value_cop": Decimal("0.00")}
            )
            cell["count"] += 1
            cell["total_value_cop"] += c.get("contract_value_cop") or Decimal("0.00")

        competitors_out.append(
            {
                "document_normalized": doc,
                "name": display_name,
                "summary": bundle["summary"],
                "top_entities": bundle["by_entity"][:5],
                "top_modalities": bundle["by_modality"][:5],
                "by_year": bundle["by_year"],
                "top_sectors": sorted(
                    {c.get("sector") for c in contracts if c.get("sector")}
                )[:8],
            }
        )

    # Identify entities shared by 2 or more compared contractors
    shared_entities: List[Dict[str, Any]] = []
    for ent_name, per_doc in entity_matrix.items():
        if len(per_doc) >= 2:
            total_combined = sum((v["total_value_cop"] for v in per_doc.values()), Decimal("0.00"))
            shared_entities.append(
                {
                    "entity_name": ent_name,
                    "competitors_present": len(per_doc),
                    "total_combined_value_cop": total_combined,
                    "breakdown": {
                        d: {"count": v["count"], "total_value_cop": v["total_value_cop"]}
                        for d, v in per_doc.items()
                    },
                }
            )
    shared_entities.sort(key=lambda x: (x["competitors_present"], x["total_combined_value_cop"]), reverse=True)

    return {
        "generated_at_utc": generated_at,
        "match_policy": "EXACT_NORMALIZED_DOCUMENT_ONLY",
        "compared_count": len(competitors_out),
        "competitors": competitors_out,
        "shared_entities_count": len(shared_entities),
        "shared_entities": shared_entities[:25],
    }
