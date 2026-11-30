"""NEXORA MARKET DISCOVERY & EXPLORER — 7-dimension Opportunity Index, Recurrent Needs, and Market Analytics."""
from collections import defaultdict
import csv
from datetime import datetime, timezone
from decimal import Decimal
import io
from statistics import median
from typing import Any, Dict, List, Optional, Tuple

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.base import sanitize_soql_literal
from app.connectors.colombia.secop_contracts import (
    SECOP2_CONTRACTS_SELECT,
    THRESHOLD_200M_COP,
    normalize_secop2_row,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.models.procurement import Contract, EtlSyncRun
from app.modules.market.classifier import classify_contract_market

DEFAULT_OPPORTUNITY_WEIGHTS: Dict[str, float] = {
    "demand": 0.20,
    "growth": 0.15,
    "recurrence": 0.15,
    "buyer_diversity": 0.15,
    "supplier_concentration": 0.10,
    "geo_coverage": 0.10,
    "economic_value": 0.15,
}

VALUE_RANGE_BUCKETS: Tuple[Tuple[str, Decimal, Decimal], ...] = (
    ("Hasta $20M COP", Decimal("0"), Decimal("20000000")),
    ("$20M – $50M COP", Decimal("20000000.01"), Decimal("50000000")),
    ("$50M – $100M COP", Decimal("50000000.01"), Decimal("100000000")),
    ("$100M – $150M COP", Decimal("100000000.01"), Decimal("150000000")),
    ("$150M – $200M COP", Decimal("150000000.01"), Decimal("200000000")),
    ("Más de $200M COP", Decimal("200000000.01"), Decimal("999999999999999")),
)


def _contract_model_to_dict(c: Contract) -> Dict[str, Any]:
    effective_cat = c.market_category_override or c.market_category or "Otros Bienes y Servicios"
    return {
        "id": str(c.id),
        "contract_id": c.source_record_id,
        "entity_name": c.entity_name,
        "entity_nit": c.entity_nit_normalized,
        "department": c.department or "No especificado",
        "municipality": c.municipality or "No especificado",
        "contractor_doc": c.contractor_doc_normalized,
        "contractor_name": c.contractor_name,
        "modality": c.modality or "No especificada",
        "status": c.status or "No especificado",
        "unspsc_code": c.unspsc_code,
        "unspsc_segment": c.unspsc_segment,
        "object_description": c.object_description or "",
        "market_category": effective_cat,
        "original_market_category": c.market_category,
        "market_category_override": c.market_category_override,
        "recurrent_need_cluster": c.recurrent_need_cluster or "Otros / Por Clasificar",
        "classification_method": "USER_OVERRIDE" if c.market_category_override else (c.classification_method or "SEMANTIC_RULES"),
        "contract_value_cop": c.contract_value_cop,
        "signed_at": c.signed_at.isoformat() if c.signed_at else None,
        "signed_year": c.signed_year,
        "signed_month": c.signed_month,
        "source_url": c.source_url,
    }


async def load_market_universe(
    db: Optional[AsyncSession],
    year: int = 2026,
    max_value_cop: Decimal = THRESHOLD_200M_COP,
    min_value_cop: Optional[Decimal] = None,
    department: Optional[str] = None,
    municipality: Optional[str] = None,
    category: Optional[str] = None,
    modality: Optional[str] = None,
    keyword: Optional[str] = None,
    live_fallback_limit: int = 400,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Load market contracts from persisted DB first; fall back transparently to a live SODA sample if DB empty."""
    records: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {
        "data_origin": "DATABASE_ETL",
        "last_sync_at": None,
        "note": "Datos consultados desde la base analítica local sincronizada con SECOP II (jbjy-vk9h).",
    }

    if db is not None:
        try:
            stmt = select(Contract).where(
                Contract.country_code == "CO",
                Contract.contract_value_cop <= max_value_cop,
                Contract.contract_value_cop > 0,
            )
            if year:
                stmt = stmt.where(Contract.signed_year == year)
            if min_value_cop is not None:
                stmt = stmt.where(Contract.contract_value_cop >= min_value_cop)
            if department:
                stmt = stmt.where(Contract.department.ilike(f"%{department}%"))
            if municipality:
                stmt = stmt.where(Contract.municipality.ilike(f"%{municipality}%"))
            if modality:
                stmt = stmt.where(Contract.modality.ilike(f"%{modality}%"))
            stmt = stmt.order_by(desc(Contract.signed_at)).limit(5000)

            db_rows = (await db.execute(stmt)).scalars().all()
            records = [_contract_model_to_dict(r) for r in db_rows]

            last_run = (
                await db.execute(
                    select(EtlSyncRun)
                    .where(EtlSyncRun.status == "COMPLETED")
                    .order_by(desc(EtlSyncRun.finished_at))
                    .limit(1)
                )
            ).scalar_one_or_none()
            if last_run and last_run.finished_at:
                meta["last_sync_at"] = last_run.finished_at.isoformat()
        except Exception:
            records = []

    # Transparent live SODA sample fallback if local DB has no synced records yet
    if not records:
        client = SocrataClient()
        ds_id = COLOMBIA_DATASETS["secop2_contracts"].dataset_id
        clauses = [
            f"fecha_de_firma >= '{int(year)}-01-01T00:00:00'",
            f"fecha_de_firma <= '{int(year)}-12-31T23:59:59'",
            f"valor_del_contrato <= {max_value_cop}",
            "valor_del_contrato > 0",
        ]
        if min_value_cop is not None:
            clauses.append(f"valor_del_contrato >= {min_value_cop}")
        if department:
            clauses.append(f"upper(departamento) like '%{sanitize_soql_literal(department).upper()}%'")
        if municipality:
            clauses.append(f"upper(ciudad) like '%{sanitize_soql_literal(municipality).upper()}%'")
        if modality:
            clauses.append(f"modalidad_de_contratacion='{sanitize_soql_literal(modality)}'")

        fetched_at = datetime.now(timezone.utc).isoformat()
        raw_rows = await client.query(
            dataset_id=ds_id,
            select=SECOP2_CONTRACTS_SELECT,
            where=" AND ".join(clauses),
            q=sanitize_soql_literal(keyword) if keyword and keyword.strip() else None,
            order="fecha_de_firma DESC",
            limit=live_fallback_limit,
        )
        for r in raw_rows:
            norm = normalize_secop2_row(r, fetched_at)
            cls = classify_contract_market(
                unspsc_code=norm.get("unspsc_code"),
                object_description=norm.get("object_description"),
                contract_type=norm.get("contract_type"),
            )
            signed_s = norm.get("signed_at")
            records.append(
                {
                    "id": norm["contract_id"],
                    "contract_id": norm["contract_id"],
                    "entity_name": norm["entity_name"],
                    "entity_nit": norm.get("entity_nit"),
                    "department": norm.get("department") or "No especificado",
                    "municipality": norm.get("municipality") or "No especificado",
                    "contractor_doc": norm.get("contractor_doc") or "NO_DEFINIDO",
                    "contractor_name": norm["contractor_name"],
                    "modality": norm.get("modality") or "No especificada",
                    "status": norm.get("status") or "No especificado",
                    "unspsc_code": norm.get("unspsc_code"),
                    "unspsc_segment": cls["unspsc_segment"],
                    "object_description": norm.get("object_description") or "",
                    "market_category": cls["market_category"],
                    "original_market_category": cls["market_category"],
                    "market_category_override": None,
                    "recurrent_need_cluster": cls["recurrent_need_cluster"],
                    "classification_method": cls["classification_method"],
                    "contract_value_cop": norm["contract_value_cop"],
                    "signed_at": signed_s,
                    "signed_year": norm.get("signed_year"),
                    "signed_month": int(signed_s[5:7]) if signed_s and len(signed_s) >= 7 else None,
                    "source_url": norm.get("source_url"),
                }
            )
        meta = {
            "data_origin": "LIVE_SODA_SAMPLE",
            "last_sync_at": fetched_at,
            "note": (
                f"Muestra en vivo de {len(records)} contratos recientes de SECOP II (jbjy-vk9h). "
                "Ejecute la sincronización ETL para analizar históricos masivos en PostgreSQL."
            ),
        }

    # In-memory refinement for category and keyword
    if category:
        cat_low = category.strip().lower()
        records = [r for r in records if (r.get("market_category") or "").lower() == cat_low]
    if keyword and keyword.strip() and meta["data_origin"] == "DATABASE_ETL":
        kw = keyword.strip().lower()
        records = [
            r
            for r in records
            if kw in (r.get("object_description") or "").lower()
            or kw in (r.get("recurrent_need_cluster") or "").lower()
            or kw in (r.get("entity_name") or "").lower()
        ]

    return records, meta


def compute_opportunity_niches(
    records: List[Dict[str, Any]],
    weights: Optional[Dict[str, float]] = None,
    min_contracts_per_niche: int = 2,
) -> Dict[str, Any]:
    """Discover market niches & recurrent needs using the transparent 7-dimension Opportunity Index."""
    w = dict(DEFAULT_OPPORTUNITY_WEIGHTS)
    if weights:
        for k, v in weights.items():
            if k in w and v >= 0:
                w[k] = float(v)
    w_sum = sum(w.values()) or 1.0
    w = {k: round(v / w_sum, 4) for k, v in w.items()}

    # Group contracts by validated recurrent need cluster
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        cluster = r.get("recurrent_need_cluster") or "Otros / Por Clasificar"
        groups[cluster].append(r)

    raw_metrics: List[Dict[str, Any]] = []
    for niche_name, items in groups.items():
        if len(items) < min_contracts_per_niche:
            continue

        values = [Decimal(str(x["contract_value_cop"])) for x in items]
        total_val = sum(values, Decimal("0.00"))
        avg_val = (total_val / len(items)).quantize(Decimal("0.01"))
        med_val = Decimal(str(median([float(v) for v in values]))).quantize(Decimal("0.01"))

        buyers = defaultdict(lambda: {"count": 0, "value": Decimal("0.00")})
        suppliers = defaultdict(lambda: {"name": "", "count": 0, "value": Decimal("0.00")})
        depts = set()
        munis = set()
        by_month = defaultdict(lambda: {"count": 0, "value": Decimal("0.00")})

        for x in items:
            v = Decimal(str(x["contract_value_cop"]))
            ent = x.get("entity_name") or "Sin nombre"
            buyers[ent]["count"] += 1
            buyers[ent]["value"] += v

            sdoc = x.get("contractor_doc") or "NO_DEFINIDO"
            suppliers[sdoc]["name"] = x.get("contractor_name") or sdoc
            suppliers[sdoc]["count"] += 1
            suppliers[sdoc]["value"] += v

            if x.get("department") and x["department"] != "No especificado":
                depts.add(x["department"])
            if x.get("municipality") and x["municipality"] != "No especificado":
                munis.add(x["municipality"])
            if x.get("signed_at"):
                ym = x["signed_at"][:7]
                by_month[ym]["count"] += 1
                by_month[ym]["value"] += v

        # Supplier concentration (HHI & Top-3 share)
        total_float = float(total_val) or 1.0
        shares = [float(s["value"]) / total_float for s in suppliers.values()]
        hhi = sum(sh * sh for sh in shares)  # 0..1 (1 = single supplier monopoly)
        sorted_suppliers = sorted(suppliers.items(), key=lambda kv: kv[1]["value"], reverse=True)
        top3_share_pct = round(sum(float(kv[1]["value"]) for kv in sorted_suppliers[:3]) / total_float * 100.0, 1)

        # Demand trend (second half vs first half of observed months)
        months_sorted = sorted(by_month.items())
        if len(months_sorted) >= 2:
            mid = len(months_sorted) // 2
            first_half = sum(m[1]["count"] for m in months_sorted[:mid]) or 1
            second_half = sum(m[1]["count"] for m in months_sorted[mid:])
            growth_ratio = (second_half - first_half) / first_half
        else:
            growth_ratio = 0.0

        repeat_buyers = sum(1 for b in buyers.values() if b["count"] >= 2)
        recurrence_score_raw = len(months_sorted) + repeat_buyers * 1.5

        category = items[0].get("market_category") or "General"
        raw_metrics.append(
            {
                "niche_name": niche_name,
                "category": category,
                "contracts_count": len(items),
                "total_value_cop": total_val,
                "average_value_cop": avg_val,
                "median_value_cop": med_val,
                "buyers_count": len(buyers),
                "repeat_buyers_count": repeat_buyers,
                "suppliers_count": len(suppliers),
                "hhi": round(hhi, 3),
                "top3_supplier_share_pct": top3_share_pct,
                "departments_count": len(depts),
                "municipalities_count": len(munis),
                "departments_sample": sorted(depts)[:6],
                "active_months": len(months_sorted),
                "growth_ratio": round(growth_ratio, 3),
                "recurrence_raw": recurrence_score_raw,
                "historical_evolution": [
                    {"month": ym, "count": d["count"], "total_value_cop": str(d["value"])}
                    for ym, d in months_sorted
                ],
                "top_buyers": [
                    {"entity_name": k, "count": v["count"], "total_value_cop": str(v["value"])}
                    for k, v in sorted(buyers.items(), key=lambda kv: kv[1]["value"], reverse=True)[:5]
                ],
                "identified_suppliers": [
                    {"document": k, "name": v["name"], "count": v["count"], "total_value_cop": str(v["value"])}
                    for k, v in sorted_suppliers[:5]
                ],
                "sample_official_links": [
                    {
                        "contract_id": x["contract_id"],
                        "entity_name": x["entity_name"],
                        "value_cop": str(x["contract_value_cop"]),
                        "object_preview": (x.get("object_description") or "")[:120],
                        "url": x.get("source_url"),
                    }
                    for x in items[:4]
                ],
            }
        )

    if not raw_metrics:
        return {
            "methodology": {
                "weights": w,
                "formula": "Índice 0-100 ponderado por 7 dimensiones normalizadas min-max sobre el universo analizado.",
                "disclaimer": (
                    "Poca competencia observada NO garantiza rentabilidad ni viabilidad comercial; "
                    "puede reflejar barreras técnicas, requisitos habilitantes o baja rentabilidad."
                ),
            },
            "niches_count": 0,
            "niches": [],
        }

    # Min-max normalization across discovered niches for transparent 0-100 scoring
    max_demand = max(m["contracts_count"] for m in raw_metrics) or 1
    max_buyers = max(m["buyers_count"] for m in raw_metrics) or 1
    max_geo = max(m["departments_count"] for m in raw_metrics) or 1
    max_val = max(float(m["total_value_cop"]) for m in raw_metrics) or 1.0
    max_rec = max(m["recurrence_raw"] for m in raw_metrics) or 1.0

    scored: List[Dict[str, Any]] = []
    for m in raw_metrics:
        s_demand = (m["contracts_count"] / max_demand) * 100.0
        s_growth = max(0.0, min(100.0, 50.0 + m["growth_ratio"] * 50.0))
        s_recurrence = (m["recurrence_raw"] / max_rec) * 100.0
        s_buyers = (m["buyers_count"] / max_buyers) * 100.0
        # Moderate/low supplier concentration scores higher on openness, balanced against extreme monopoly risk
        s_concentration = (1.0 - m["hhi"]) * 100.0
        s_geo = (m["departments_count"] / max_geo) * 100.0
        s_value = (float(m["total_value_cop"]) / max_val) * 100.0

        total_score = round(
            s_demand * w["demand"]
            + s_growth * w["growth"]
            + s_recurrence * w["recurrence"]
            + s_buyers * w["buyer_diversity"]
            + s_concentration * w["supplier_concentration"]
            + s_geo * w["geo_coverage"]
            + s_value * w["economic_value"],
            1,
        )

        comp_level = "BAJA (alta concentración)" if m["hhi"] >= 0.35 else ("MEDIA" if m["hhi"] >= 0.15 else "ALTA (mercado atomizado)")
        trend_label = "CRECIENTE" if m["growth_ratio"] > 0.10 else ("DECRECIENTE" if m["growth_ratio"] < -0.10 else "ESTABLE")

        reasons = [
            f"Registra {m['contracts_count']} contratos por ${int(m['total_value_cop']):,} COP (mediana: ${int(m['median_value_cop']):,} COP).",
            f"Demanda distribuida en {m['buyers_count']} entidad(es) compradora(s) y {m['departments_count']} departamento(s).",
            f"Participan {m['suppliers_count']} proveedor(es) distintos (Top-3 concentra {m['top3_supplier_share_pct']}% del valor).",
        ]
        risks = [
            "El valor contractual bruto NO equivale a utilidad comercial ni margen neto.",
            "Una menor cantidad de proveedores observados puede obedecer a requisitos técnicos habilitantes, experiencia exigida o barreras locales.",
            "Contratos históricos celebrados no garantizan futuras adjudicaciones en la misma entidad.",
        ]

        scored.append(
            {
                **m,
                "total_value_cop": str(m["total_value_cop"]),
                "average_value_cop": str(m["average_value_cop"]),
                "median_value_cop": str(m["median_value_cop"]),
                "observable_competition_level": comp_level,
                "demand_trend": trend_label,
                "opportunity_index": total_score,
                "score_breakdown": {
                    "demand": round(s_demand, 1),
                    "growth": round(s_growth, 1),
                    "recurrence": round(s_recurrence, 1),
                    "buyer_diversity": round(s_buyers, 1),
                    "supplier_concentration": round(s_concentration, 1),
                    "geo_coverage": round(s_geo, 1),
                    "economic_value": round(s_value, 1),
                },
                "justification_reasons": reasons,
                "risks_and_limitations": risks,
            }
        )

    scored.sort(key=lambda x: (x["opportunity_index"], x["contracts_count"]), reverse=True)
    return {
        "methodology": {
            "weights": w,
            "formula": "Índice 0-100 ponderado por 7 dimensiones: Demanda, Crecimiento, Recurrencia, Diversidad de Compradores, Concentración de Proveedores, Cobertura Geográfica y Valor Económico.",
            "disclaimer": (
                "Poca competencia observada NO garantiza rentabilidad ni oportunidad segura; "
                "evalúe siempre requisitos habilitantes, costos logísticos y márgenes reales."
            ),
        },
        "niches_count": len(scored),
        "niches": scored,
    }


def compute_market_analytics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute value ranges, category rankings, supplier concentration, buyer/supplier/geo rankings."""
    total_val = sum((Decimal(str(r["contract_value_cop"])) for r in records), Decimal("0.00"))
    buyers_set = {r["entity_name"] for r in records if r.get("entity_name")}
    suppliers_set = {r["contractor_doc"] for r in records if r.get("contractor_doc")}

    # Value range distribution
    ranges = []
    for label, lo, hi in VALUE_RANGE_BUCKETS:
        matched = [r for r in records if lo <= Decimal(str(r["contract_value_cop"])) <= hi]
        if matched:
            ranges.append(
                {
                    "label": label,
                    "count": len(matched),
                    "total_value_cop": str(sum((Decimal(str(x["contract_value_cop"])) for x in matched), Decimal("0.00"))),
                }
            )

    def _top_by(key_fn, top_n: int = 10) -> List[Dict[str, Any]]:
        b: Dict[str, Dict[str, Any]] = {}
        for r in records:
            k = str(key_fn(r) or "No especificado")
            e = b.setdefault(k, {"label": k, "count": 0, "total_value_cop": Decimal("0.00")})
            e["count"] += 1
            e["total_value_cop"] += Decimal(str(r["contract_value_cop"]))
        items = sorted(b.values(), key=lambda x: (x["total_value_cop"], x["count"]), reverse=True)[:top_n]
        return [{"label": x["label"], "count": x["count"], "total_value_cop": str(x["total_value_cop"])} for x in items]

    # Supplier concentration per category (contracts per supplier ratio)
    cat_sup: Dict[str, Dict[str, Any]] = {}
    for r in records:
        cat = r.get("market_category") or "Otros"
        entry = cat_sup.setdefault(cat, {"contracts": 0, "suppliers": set(), "buyers": set(), "value": Decimal("0.00")})
        entry["contracts"] += 1
        entry["suppliers"].add(r.get("contractor_doc") or "NO_DEF")
        entry["buyers"].add(r.get("entity_name") or "NO_DEF")
        entry["value"] += Decimal(str(r["contract_value_cop"]))

    concentration_by_category = sorted(
        [
            {
                "category": cat,
                "contracts": d["contracts"],
                "suppliers_count": len(d["suppliers"]),
                "buyers_count": len(d["buyers"]),
                "contracts_per_supplier": round(d["contracts"] / max(len(d["suppliers"]), 1), 2),
                "total_value_cop": str(d["value"]),
            }
            for cat, d in cat_sup.items()
        ],
        key=lambda x: x["contracts"],
        reverse=True,
    )[:10]

    return {
        "kpis": {
            "total_contracts_analyzed": len(records),
            "total_value_cop": str(total_val),
            "distinct_buyers": len(buyers_set),
            "distinct_suppliers": len(suppliers_set),
        },
        "value_ranges": ranges,
        "by_category": _top_by(lambda r: r.get("market_category"), top_n=10),
        "by_department": _top_by(lambda r: r.get("department"), top_n=12),
        "by_municipality": _top_by(lambda r: r.get("municipality"), top_n=10),
        "top_buyers": _top_by(lambda r: r.get("entity_name"), top_n=10),
        "top_suppliers": _top_by(lambda r: f"{r.get('contractor_name')} ({r.get('contractor_doc')})", top_n=10),
        "by_modality": _top_by(lambda r: r.get("modality"), top_n=8),
        "concentration_by_category": concentration_by_category,
    }


def export_niches_to_xlsx(discovery_payload: Dict[str, Any]) -> bytes:
    wb = Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws = wb.active
    ws.title = "Nichos_Detectados"
    headers = [
        "Nicho / Necesidad Recurrente",
        "Categoría",
        "Índice Oportunidad (0-100)",
        "Tendencia",
        "Competencia Observable",
        "Contratos",
        "Valor Total (COP)",
        "Valor Mediano (COP)",
        "Entidades Compradoras",
        "Proveedores Identificados",
        "Top-3 Concentración (%)",
        "Departamentos",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for n in discovery_payload.get("niches", []):
        ws.append([
            n["niche_name"],
            n["category"],
            n["opportunity_index"],
            n["demand_trend"],
            n["observable_competition_level"],
            n["contracts_count"],
            float(n["total_value_cop"]),
            float(n["median_value_cop"]),
            n["buyers_count"],
            n["suppliers_count"],
            n["top3_supplier_share_pct"],
            n["departments_count"],
        ])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_niches_to_csv(discovery_payload: Dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Nicho", "Categoría", "Índice Oportunidad", "Tendencia", "Competencia",
        "Contratos", "Valor Total COP", "Valor Mediano COP", "Entidades", "Proveedores", "Top3 %", "Departamentos",
    ])
    for n in discovery_payload.get("niches", []):
        writer.writerow([
            n["niche_name"], n["category"], n["opportunity_index"], n["demand_trend"],
            n["observable_competition_level"], n["contracts_count"], n["total_value_cop"],
            n["median_value_cop"], n["buyers_count"], n["suppliers_count"],
            n["top3_supplier_share_pct"], n["departments_count"],
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")
