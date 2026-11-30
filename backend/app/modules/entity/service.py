"""NEXORA ENTITY — Public contracting entity intelligence (DAFP h7zv-k39x + SECOP II jbjy-vk9h + PAA 9sue-ezhx)."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List

from app.connectors.base import normalize_document_number, sanitize_soql_literal
from app.connectors.colombia.secop_contracts import (
    SECOP2_CONTRACTS_SELECT,
    THRESHOLD_200M_COP,
    normalize_secop2_row,
)
from app.connectors.colombia.secop_opportunities import SecopOpportunitiesConnector
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient


def _bucket_breakdown(items: List[Dict[str, Any]], key_fn, sort_asc: bool = False, top_n: int = 10) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {}
    for item in items:
        lbl = str(key_fn(item) or "No especificado")
        b = buckets.setdefault(lbl, {"label": lbl, "count": 0, "total_value_cop": Decimal("0.00")})
        b["count"] += 1
        b["total_value_cop"] += item.get("contract_value_cop") or Decimal("0.00")
    out = list(buckets.values())
    if sort_asc:
        out.sort(key=lambda x: x["label"])
    else:
        out.sort(key=lambda x: (x["total_value_cop"], x["count"]), reverse=True)
    return out[:top_n]


async def search_public_entities(query: str, limit: int = 15) -> List[Dict[str, Any]]:
    """Search official Colombian public entities in DAFP Universo de Entidades (h7zv-k39x)."""
    socrata = SocrataClient()
    cleaned = query.strip()
    digits = normalize_document_number(cleaned, strip_nit_dv=True)

    if cleaned.replace(".", "").replace("-", "").replace(" ", "").isdigit() and len(digits) >= 4:
        safe_nit = sanitize_soql_literal(digits)
        rows = await socrata.query(
            dataset_id=COLOMBIA_DATASETS["dafp_entities"].dataset_id,
            where=f"ccb_nit_inst='{safe_nit}'",
            limit=limit,
        )
    else:
        safe_q = sanitize_soql_literal(cleaned)
        rows = await socrata.query(
            dataset_id=COLOMBIA_DATASETS["dafp_entities"].dataset_id,
            q=safe_q,
            limit=limit,
        )

    return [
        {
            "entity_nit": normalize_document_number(r.get("ccb_nit_inst"), strip_nit_dv=True),
            "name": (r.get("nombre") or "").strip(),
            "order": r.get("orden"),
            "suborder": r.get("suborden"),
            "sector": r.get("sector"),
            "legal_nature": r.get("naturaleza_juridica"),
            "department": r.get("departamento"),
            "municipality": r.get("municipio"),
            "representative_name": r.get("nombre_representante"),
            "representative_role": r.get("cargo_representante"),
            "website": r.get("ccb_pagina_web"),
            "status": r.get("estado_ins"),
            "source_dataset": "h7zv-k39x",
        }
        for r in rows
        if r.get("ccb_nit_inst")
    ]


async def analyze_public_entity(entity_nit: str, limit_contracts: int = 300) -> Dict[str, Any]:
    """Build full contracting intelligence profile for a Colombian public entity."""
    fetched_at = datetime.now(timezone.utc).isoformat()
    nit_clean = normalize_document_number(entity_nit, strip_nit_dv=True)
    safe_nit = sanitize_soql_literal(nit_clean)

    socrata = SocrataClient()
    opp_conn = SecopOpportunitiesConnector(socrata=socrata)

    entity_task = socrata.query(
        dataset_id=COLOMBIA_DATASETS["dafp_entities"].dataset_id,
        where=f"ccb_nit_inst='{safe_nit}'",
        limit=3,
    )
    contracts_task = socrata.query(
        dataset_id=COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
        select=SECOP2_CONTRACTS_SELECT,
        where=f"nit_entidad='{safe_nit}'",
        order="fecha_de_firma DESC",
        limit=limit_contracts,
    )
    paa_task = opp_conn.search_paa(entity_nit=nit_clean, limit=25)

    results = await asyncio.gather(entity_task, contracts_task, paa_task, return_exceptions=True)

    entity_rows = results[0] if not isinstance(results[0], Exception) else []
    raw_contracts = results[1] if not isinstance(results[1], Exception) else []
    paa_items = results[2][0] if not isinstance(results[2], Exception) else []

    contracts = [normalize_secop2_row(r, fetched_at) for r in raw_contracts]

    total_contracts = len(contracts)
    total_value = sum((c["contract_value_cop"] for c in contracts), Decimal("0.00"))
    lte_200m = [c for c in contracts if c["contract_value_cop"] <= THRESHOLD_200M_COP]
    distinct_suppliers = len({c["contractor_doc"] for c in contracts if c.get("contractor_doc")})

    entity_meta = entity_rows[0] if entity_rows else {}
    entity_name = (
        entity_meta.get("nombre")
        or (contracts[0]["entity_name"] if contracts else None)
        or (paa_items[0]["entity_name"] if paa_items else None)
        or f"Entidad NIT {nit_clean}"
    )

    return {
        "generated_at_utc": fetched_at,
        "entity": {
            "nit_normalized": nit_clean,
            "name": entity_name,
            "order": entity_meta.get("orden") or (contracts[0].get("entity_order") if contracts else None),
            "sector": entity_meta.get("sector") or (contracts[0].get("sector") if contracts else None),
            "legal_nature": entity_meta.get("naturaleza_juridica"),
            "department": entity_meta.get("departamento") or (contracts[0].get("department") if contracts else None),
            "municipality": entity_meta.get("municipio") or (contracts[0].get("municipality") if contracts else None),
            "representative_name": entity_meta.get("nombre_representante"),
            "representative_role": entity_meta.get("cargo_representante"),
            "website": entity_meta.get("ccb_pagina_web"),
        },
        "summary": {
            "total_contracts_sampled": total_contracts,
            "total_value_cop": total_value,
            "lte_200m_count": len(lte_200m),
            "distinct_suppliers_count": distinct_suppliers,
            "projected_paa_items_count": len(paa_items),
        },
        "top_suppliers": _bucket_breakdown(
            contracts,
            lambda c: f"{c.get('contractor_name')} ({c.get('contractor_doc')})",
            top_n=10,
        ),
        "by_modality": _bucket_breakdown(contracts, lambda c: c.get("modality"), top_n=8),
        "by_year": _bucket_breakdown(
            [c for c in contracts if c.get("signed_year")],
            lambda c: str(c.get("signed_year")),
            sort_asc=True,
            top_n=12,
        ),
        "projected_paa": paa_items[:15],
        "recent_contracts": contracts[:15],
        "sources": ["h7zv-k39x", "jbjy-vk9h", "9sue-ezhx"],
    }
