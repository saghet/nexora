"""NEXORA CONTRACTS business logic: deterministic filtering, KPI aggregation, and CSV/Excel export."""
import csv
from decimal import Decimal
import io
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from app.connectors.base import normalize_document_number
from app.connectors.colombia.secop_contracts import SecopContractsConnector, THRESHOLD_200M_COP


def apply_contract_filters(
    contracts: List[Dict[str, Any]],
    lte_200m_only: bool = False,
    max_value_cop: Optional[Decimal] = None,
    min_value_cop: Optional[Decimal] = None,
    source_system: Optional[str] = None,
    year: Optional[int] = None,
    modality: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None,
) -> List[Dict[str, Any]]:
    effective_max = max_value_cop
    if lte_200m_only:
        effective_max = THRESHOLD_200M_COP if effective_max is None else min(effective_max, THRESHOLD_200M_COP)

    filtered: List[Dict[str, Any]] = []
    for c in contracts:
        val: Decimal = c.get("contract_value_cop") or Decimal("0.00")
        if effective_max is not None and val > effective_max:
            continue
        if min_value_cop is not None and val < min_value_cop:
            continue
        if source_system and source_system != "ALL" and c.get("source_system") != source_system:
            continue
        if year is not None and c.get("signed_year") != year:
            continue
        if modality and (c.get("modality") or "").strip().lower() != modality.strip().lower():
            continue
        if status and (c.get("status") or "").strip().lower() != status.strip().lower():
            continue
        if department and (c.get("department") or "").strip().lower() != department.strip().lower():
            continue
        filtered.append(c)
    return filtered


def _aggregate_breakdown(
    contracts: List[Dict[str, Any]],
    key_fn,
    sort_by_label_asc: bool = False,
    top_n: Optional[int] = None,
) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {}
    for c in contracts:
        label = key_fn(c) or "No especificado"
        entry = buckets.setdefault(str(label), {"label": str(label), "count": 0, "total_value_cop": Decimal("0.00")})
        entry["count"] += 1
        entry["total_value_cop"] += c.get("contract_value_cop") or Decimal("0.00")

    items = list(buckets.values())
    if sort_by_label_asc:
        items.sort(key=lambda x: x["label"])
    else:
        items.sort(key=lambda x: (x["total_value_cop"], x["count"]), reverse=True)
    if top_n is not None:
        items = items[:top_n]
    return items


def build_contracts_response(
    document: str,
    all_contracts: List[Dict[str, Any]],
    filtered_contracts: List[Dict[str, Any]],
    sources_meta: List[Dict[str, Any]],
    threshold_cop: Decimal = THRESHOLD_200M_COP,
) -> Dict[str, Any]:
    doc_norm = normalize_document_number(document, strip_nit_dv=True)

    total_count = len(filtered_contracts)
    total_val = sum((c.get("contract_value_cop") or Decimal("0.00") for c in filtered_contracts), Decimal("0.00"))
    avg_val = (total_val / total_count).quantize(Decimal("0.01")) if total_count > 0 else Decimal("0.00")

    lte_list = [c for c in filtered_contracts if (c.get("contract_value_cop") or Decimal("0.00")) <= threshold_cop]
    lte_val = sum((c.get("contract_value_cop") or Decimal("0.00") for c in lte_list), Decimal("0.00"))

    entities = {c.get("entity_name") for c in filtered_contracts if c.get("entity_name")}
    with_adds = [c for c in filtered_contracts if (c.get("additions_count") or 0) > 0]
    total_adds = sum((c.get("additions_count") or 0) for c in filtered_contracts)

    secop2_cnt = sum(1 for c in filtered_contracts if c.get("source_system") == "SECOP_II")
    secop1_cnt = sum(1 for c in filtered_contracts if c.get("source_system") == "SECOP_I")

    names_observed = sorted({c.get("contractor_name") for c in all_contracts if c.get("contractor_name")})

    available_filters = {
        "years": sorted({c["signed_year"] for c in all_contracts if c.get("signed_year")}, reverse=True),
        "modalities": sorted({c["modality"] for c in all_contracts if c.get("modality")}),
        "statuses": sorted({c["status"] for c in all_contracts if c.get("status")}),
        "departments": sorted({c["department"] for c in all_contracts if c.get("department")}),
    }

    return {
        "query_document_normalized": doc_norm,
        "contractor_names_observed": names_observed,
        "match_policy": "EXACT_NORMALIZED_DOCUMENT_ONLY",
        "summary": {
            "total_contracts": total_count,
            "total_value_cop": total_val,
            "average_value_cop": avg_val,
            "lte_200m_count": len(lte_list),
            "lte_200m_value_cop": lte_val,
            "threshold_cop": threshold_cop,
            "distinct_entities_count": len(entities),
            "contracts_with_additions_count": len(with_adds),
            "total_additions_count": total_adds,
            "secop2_count": secop2_cnt,
            "secop1_count": secop1_cnt,
        },
        "by_entity": _aggregate_breakdown(filtered_contracts, lambda c: c.get("entity_name"), top_n=12),
        "by_modality": _aggregate_breakdown(filtered_contracts, lambda c: c.get("modality"), top_n=10),
        "by_year": _aggregate_breakdown(
            [c for c in filtered_contracts if c.get("signed_year")],
            lambda c: str(c.get("signed_year")),
            sort_by_label_asc=True,
        ),
        "by_status": _aggregate_breakdown(filtered_contracts, lambda c: c.get("status"), top_n=10),
        "available_filters": available_filters,
        "sources": sources_meta,
        "contracts": filtered_contracts,
    }


def export_contracts_to_csv(response_data: Dict[str, Any]) -> bytes:
    """Export filtered contracts to UTF-8 BOM CSV (opens cleanly in Excel Colombia)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Sistema",
        "ID Contrato",
        "Referencia",
        "Entidad Contratante",
        "NIT Entidad",
        "Departamento",
        "Municipio",
        "Documento Contratista",
        "Contratista",
        "Modalidad",
        "Tipo de Contrato",
        "Estado",
        "Fecha Firma",
        "Valor Contrato (COP)",
        "<= $200M COP",
        "Adiciones/Modificaciones",
        "Objeto",
        "URL Oficial",
    ])
    for c in response_data["contracts"]:
        writer.writerow([
            c.get("source_system", ""),
            c.get("contract_id", ""),
            c.get("reference") or "",
            c.get("entity_name", ""),
            c.get("entity_nit") or "",
            c.get("department") or "",
            c.get("municipality") or "",
            c.get("contractor_doc", ""),
            c.get("contractor_name", ""),
            c.get("modality") or "",
            c.get("contract_type") or "",
            c.get("status") or "",
            c.get("signed_at") or "",
            str(c.get("contract_value_cop", "0.00")),
            "SI" if c.get("is_lte_200m_cop") else "NO",
            c.get("additions_count", 0),
            (c.get("object_description") or "").replace("\n", " "),
            c.get("source_url") or "",
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def export_contracts_to_xlsx(response_data: Dict[str, Any]) -> bytes:
    """Export structured multi-sheet Excel workbook: Resumen, Contratos, Adiciones."""
    wb = Workbook()

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # Sheet 1: Resumen
    ws_sum = wb.active
    ws_sum.title = "Resumen"
    ws_sum.append(["NEXORA — BUSINESS INTELLIGENCE PLATFORM", "Reporte Contractual Oficial"])
    ws_sum.append(["Documento Consultado (Normalizado)", response_data["query_document_normalized"]])
    ws_sum.append(["Política de Coincidencia", "Identificación Exacta Normalizada (sin asociación por nombre)"])
    ws_sum.append([])
    s = response_data["summary"]
    ws_sum.append(["Indicador", "Valor"])
    for cell in ws_sum[5]:
        cell.fill = header_fill
        cell.font = header_font
    ws_sum.append(["Total Contratos", s["total_contracts"]])
    ws_sum.append(["Valor Acumulado (COP)", float(s["total_value_cop"])])
    ws_sum.append(["Valor Promedio (COP)", float(s["average_value_cop"])])
    ws_sum.append(["Contratos <= Umbral (Cant.)", s["lte_200m_count"]])
    ws_sum.append(["Contratos <= Umbral (COP)", float(s["lte_200m_value_cop"])])
    ws_sum.append(["Umbral Configurado (COP)", float(s["threshold_cop"])])
    ws_sum.append(["Entidades Contratantes Distintas", s["distinct_entities_count"]])
    ws_sum.append(["Contratos con Adiciones", s["contracts_with_additions_count"]])
    ws_sum.append(["Total Adiciones/Modificaciones", s["total_additions_count"]])
    ws_sum.column_dimensions["A"].width = 38
    ws_sum.column_dimensions["B"].width = 32

    # Sheet 2: Contratos
    ws_c = wb.create_sheet("Contratos")
    headers_c = [
        "Sistema", "ID Contrato", "Entidad Contratante", "NIT Entidad", "Departamento",
        "Municipio", "Contratista", "Modalidad", "Estado", "Fecha Firma",
        "Valor (COP)", "<= $200M", "Adiciones", "Objeto", "URL Oficial",
    ]
    ws_c.append(headers_c)
    for cell in ws_c[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for c in response_data["contracts"]:
        ws_c.append([
            c.get("source_system", ""),
            c.get("contract_id", ""),
            c.get("entity_name", ""),
            c.get("entity_nit") or "",
            c.get("department") or "",
            c.get("municipality") or "",
            c.get("contractor_name", ""),
            c.get("modality") or "",
            c.get("status") or "",
            c.get("signed_at") or "",
            float(c.get("contract_value_cop") or 0),
            "SI" if c.get("is_lte_200m_cop") else "NO",
            c.get("additions_count", 0),
            (c.get("object_description") or "")[:500],
            c.get("source_url") or "",
        ])

    # Sheet 3: Adiciones
    ws_a = wb.create_sheet("Adiciones")
    ws_a.append(["ID Contrato", "ID Adición", "Tipo", "Fecha Registro", "Descripción"])
    for cell in ws_a[1]:
        cell.fill = header_fill
        cell.font = header_font
    for c in response_data["contracts"]:
        for add in c.get("additions", []):
            ws_a.append([
                c.get("contract_id", ""),
                add.get("addition_id", ""),
                add.get("addition_type", ""),
                add.get("registered_at") or "",
                add.get("description", ""),
            ])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


async def execute_contracts_search(
    document: str,
    lte_200m_only: bool = False,
    max_value_cop: Optional[Decimal] = None,
    min_value_cop: Optional[Decimal] = None,
    source_system: Optional[str] = None,
    year: Optional[int] = None,
    modality: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None,
    include_secop1: bool = True,
    include_additions: bool = True,
    threshold_cop: Decimal = THRESHOLD_200M_COP,
    connector: Optional[SecopContractsConnector] = None,
) -> Dict[str, Any]:
    conn = connector or SecopContractsConnector()
    all_contracts, sources_meta = await conn.search_by_document(
        document=document,
        include_secop1=include_secop1,
        include_additions=include_additions,
    )
    filtered = apply_contract_filters(
        all_contracts,
        lte_200m_only=lte_200m_only,
        max_value_cop=max_value_cop,
        min_value_cop=min_value_cop,
        source_system=source_system,
        year=year,
        modality=modality,
        status=status,
        department=department,
    )
    return build_contracts_response(
        document=document,
        all_contracts=all_contracts,
        filtered_contracts=filtered,
        sources_meta=sources_meta,
        threshold_cop=threshold_cop,
    )
