"""NEXORA Executive Dashboard — Real-time official Colombia aggregations via SODA GROUP BY."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.connectors.base import parse_cop_amount, sanitize_soql_literal
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient


def _to_int(val: Any) -> int:
    try:
        return int(float(str(val or "0")))
    except (ValueError, TypeError):
        return 0


def _norm_group(rows: Any, label_field: str) -> List[Dict[str, Any]]:
    if isinstance(rows, Exception) or not isinstance(rows, list):
        return []
    out: List[Dict[str, Any]] = []
    for r in rows:
        lbl = str(r.get(label_field) or "No especificado").strip()
        out.append(
            {
                "label": lbl,
                "count": _to_int(r.get("cnt")),
                "total_value_cop": str(parse_cop_amount(r.get("total_val"))),
            }
        )
    return out


async def build_dashboard_overview(
    year: int = 2026,
    department: Optional[str] = None,
    lte_200m_only: bool = False,
) -> Dict[str, Any]:
    """Run parallel SODA GROUP BY aggregations over official SECOP II datasets."""
    generated_at = datetime.now(timezone.utc).isoformat()
    socrata = SocrataClient()

    contracts_ds = COLOMBIA_DATASETS["secop2_contracts"].dataset_id
    processes_ds = COLOMBIA_DATASETS["secop2_processes"].dataset_id

    # Build deterministic WHERE clauses for contracts
    c_clauses = [
        f"fecha_de_firma >= '{year}-01-01T00:00:00'",
        f"fecha_de_firma <= '{year}-12-31T23:59:59'",
    ]
    if department:
        safe_d = sanitize_soql_literal(department)
        c_clauses.append(f"upper(departamento) like '%{safe_d.upper()}%'")
    if lte_200m_only:
        c_clauses.append("valor_del_contrato <= 200000000")
    c_where = " AND ".join(c_clauses)

    lte_where = " AND ".join(c_clauses + ([] if lte_200m_only else ["valor_del_contrato <= 200000000"]))

    # Build WHERE clause for open processes
    p_clauses = [
        "estado_de_apertura_del_proceso='Abierto'",
        f"fecha_de_publicacion_del >= '{year}-01-01T00:00:00'",
    ]
    if department:
        safe_d = sanitize_soql_literal(department)
        p_clauses.append(f"upper(departamento_entidad) like '%{safe_d.upper()}%'")
    if lte_200m_only:
        p_clauses.append("precio_base <= 200000000")
    p_where = " AND ".join(p_clauses)

    # Execute 8 fast aggregate queries in parallel
    results = await asyncio.gather(
        # 0: Total contracts + total value
        socrata.query(
            dataset_id=contracts_ds,
            select="count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            limit=1,
        ),
        # 1: Contracts <= 200M COP
        socrata.query(
            dataset_id=contracts_ds,
            select="count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=lte_where,
            limit=1,
        ),
        # 2: Open processes count + budget
        socrata.query(
            dataset_id=processes_ds,
            select="count(*) as cnt, sum(precio_base) as total_val",
            where=p_where,
            limit=1,
        ),
        # 3: Monthly evolution of contracts
        socrata.query(
            dataset_id=contracts_ds,
            select="date_trunc_ym(fecha_de_firma) as ym, count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            group="ym",
            order="ym ASC",
            limit=12,
        ),
        # 4: Top contracting entities
        socrata.query(
            dataset_id=contracts_ds,
            select="nombre_entidad as lbl, count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            group="nombre_entidad",
            order="total_val DESC",
            limit=8,
        ),
        # 5: Geographic distribution by department
        socrata.query(
            dataset_id=contracts_ds,
            select="departamento as lbl, count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            group="departamento",
            order="cnt DESC",
            limit=10,
        ),
        # 6: By modality
        socrata.query(
            dataset_id=contracts_ds,
            select="modalidad_de_contratacion as lbl, count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            group="modalidad_de_contratacion",
            order="cnt DESC",
            limit=8,
        ),
        # 7: By economic sector
        socrata.query(
            dataset_id=contracts_ds,
            select="sector as lbl, count(*) as cnt, sum(valor_del_contrato) as total_val",
            where=c_where,
            group="sector",
            order="total_val DESC",
            limit=8,
        ),
        # 8: Monthly evolution of open opportunities
        socrata.query(
            dataset_id=processes_ds,
            select="date_trunc_ym(fecha_de_publicacion_del) as ym, count(*) as cnt, sum(precio_base) as total_val",
            where=p_where,
            group="ym",
            order="ym ASC",
            limit=12,
        ),
        return_exceptions=True,
    )

    tot_row = results[0][0] if (not isinstance(results[0], Exception) and results[0]) else {}
    lte_row = results[1][0] if (not isinstance(results[1], Exception) and results[1]) else {}
    opp_row = results[2][0] if (not isinstance(results[2], Exception) and results[2]) else {}

    monthly_contracts = []
    if not isinstance(results[3], Exception) and isinstance(results[3], list):
        for r in results[3]:
            ym = str(r.get("ym") or "")[:7]
            if ym:
                monthly_contracts.append(
                    {
                        "label": ym,
                        "count": _to_int(r.get("cnt")),
                        "total_value_cop": str(parse_cop_amount(r.get("total_val"))),
                    }
                )

    monthly_opps = []
    if not isinstance(results[8], Exception) and isinstance(results[8], list):
        for r in results[8]:
            ym = str(r.get("ym") or "")[:7]
            if ym:
                monthly_opps.append(
                    {
                        "label": ym,
                        "count": _to_int(r.get("cnt")),
                        "total_value_cop": str(parse_cop_amount(r.get("total_val"))),
                    }
                )

    return {
        "generated_at_utc": generated_at,
        "filters": {
            "year": year,
            "department": department or "TODOS",
            "lte_200m_only": lte_200m_only,
        },
        "kpis": {
            "total_contracts": _to_int(tot_row.get("cnt")),
            "total_value_cop": str(parse_cop_amount(tot_row.get("total_val"))),
            "lte_200m_contracts": _to_int(lte_row.get("cnt")),
            "lte_200m_value_cop": str(parse_cop_amount(lte_row.get("total_val"))),
            "open_processes_count": _to_int(opp_row.get("cnt")),
            "open_processes_budget_cop": str(parse_cop_amount(opp_row.get("total_val"))),
            "verified_official_sources": len(COLOMBIA_DATASETS),
        },
        "charts": {
            "contracts_by_month": monthly_contracts,
            "top_entities": _norm_group(results[4], "lbl"),
            "by_department": _norm_group(results[5], "lbl"),
            "by_modality": _norm_group(results[6], "lbl"),
            "by_sector": _norm_group(results[7], "lbl"),
            "opportunities_by_month": monthly_opps,
        },
        "sources": [contracts_ds, processes_ds],
    }
