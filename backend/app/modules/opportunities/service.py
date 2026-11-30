"""NEXORA OPPORTUNITIES service: deterministic KPIs and breakdowns for open processes and PAA."""
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.connectors.colombia.secop_opportunities import SecopOpportunitiesConnector, THRESHOLD_200M_COP


def _breakdown(items: List[Dict[str, Any]], label_key: str, value_key: str, top_n: int = 8) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {}
    for it in items:
        lbl = str(it.get(label_key) or "No especificado")
        entry = buckets.setdefault(lbl, {"label": lbl, "count": 0, "total_value_cop": Decimal("0.00")})
        entry["count"] += 1
        entry["total_value_cop"] += it.get(value_key) or Decimal("0.00")
    out = sorted(buckets.values(), key=lambda x: (x["total_value_cop"], x["count"]), reverse=True)
    return out[:top_n]


async def get_open_processes_opportunities(
    keyword: Optional[str] = None,
    department: Optional[str] = None,
    municipality: Optional[str] = None,
    modality: Optional[str] = None,
    unspsc_prefix: Optional[str] = None,
    min_price_cop: Optional[Decimal] = None,
    max_price_cop: Optional[Decimal] = None,
    lte_200m_only: bool = False,
    open_only: bool = True,
    limit: int = 80,
) -> Dict[str, Any]:
    effective_max = max_price_cop
    if lte_200m_only:
        effective_max = THRESHOLD_200M_COP if effective_max is None else min(effective_max, THRESHOLD_200M_COP)

    conn = SecopOpportunitiesConnector()
    items, meta = await conn.search_open_processes(
        keyword=keyword,
        department=department,
        municipality=municipality,
        modality=modality,
        unspsc_prefix=unspsc_prefix,
        min_price_cop=min_price_cop,
        max_price_cop=effective_max,
        open_only=open_only,
        limit=limit,
    )

    total_budget = sum((x["base_price_cop"] for x in items), Decimal("0.00"))
    lte_count = sum(1 for x in items if x["is_lte_200m_cop"])
    distinct_entities = len({x["entity_name"] for x in items if x.get("entity_name")})

    return {
        "source": meta,
        "summary": {
            "total_opportunities": len(items),
            "total_budget_cop": total_budget,
            "lte_200m_count": lte_count,
            "distinct_buyers_count": distinct_entities,
        },
        "by_entity": _breakdown(items, "entity_name", "base_price_cop", top_n=8),
        "by_department": _breakdown(items, "department", "base_price_cop", top_n=8),
        "by_modality": _breakdown(items, "modality", "base_price_cop", top_n=8),
        "items": items,
    }


async def get_paa_opportunities(
    keyword: Optional[str] = None,
    year: Optional[int] = None,
    entity_nit: Optional[str] = None,
    modality: Optional[str] = None,
    min_value_cop: Optional[Decimal] = None,
    max_value_cop: Optional[Decimal] = None,
    lte_200m_only: bool = False,
    limit: int = 80,
) -> Dict[str, Any]:
    effective_max = max_value_cop
    if lte_200m_only:
        effective_max = THRESHOLD_200M_COP if effective_max is None else min(effective_max, THRESHOLD_200M_COP)

    conn = SecopOpportunitiesConnector()
    items, meta = await conn.search_paa(
        keyword=keyword,
        year=year,
        entity_nit=entity_nit,
        modality=modality,
        min_value_cop=min_value_cop,
        max_value_cop=effective_max,
        limit=limit,
    )

    total_expected = sum((x["expected_value_cop"] for x in items), Decimal("0.00"))
    lte_count = sum(1 for x in items if x["is_lte_200m_cop"])
    distinct_entities = len({x["entity_name"] for x in items if x.get("entity_name")})

    return {
        "source": meta,
        "summary": {
            "total_opportunities": len(items),
            "total_expected_value_cop": total_expected,
            "lte_200m_count": lte_count,
            "distinct_buyers_count": distinct_entities,
        },
        "by_entity": _breakdown(items, "entity_name", "expected_value_cop", top_n=8),
        "by_modality": _breakdown(items, "modality", "expected_value_cop", top_n=8),
        "items": items,
    }
