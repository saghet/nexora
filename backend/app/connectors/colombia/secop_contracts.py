"""NEXORA CONTRACTS — Verified Colombia Compra Eficiente connector (SECOP II, SECOP Integrado, Adiciones)."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from app.connectors.base import (
    extract_socrata_url,
    normalize_document_number,
    parse_cop_amount,
    sanitize_soql_literal,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient

THRESHOLD_200M_COP = Decimal("200000000.00")

# Explicit allowlist of fields for SECOP II Contratos (jbjy-vk9h)
# Ley 1581 minimization: intentionally EXCLUDES n_mero_de_cuenta, nombre_del_banco, tipo_de_cuenta,
# and unnecessary personal data of third parties.
SECOP2_CONTRACTS_SELECT = ",".join([
    "id_contrato",
    "referencia_del_contrato",
    "proceso_de_compra",
    "nombre_entidad",
    "nit_entidad",
    "departamento",
    "ciudad",
    "orden",
    "sector",
    "estado_contrato",
    "modalidad_de_contratacion",
    "tipo_de_contrato",
    "codigo_de_categoria_principal",
    "objeto_del_contrato",
    "descripcion_del_proceso",
    "fecha_de_firma",
    "fecha_de_inicio_del_contrato",
    "fecha_de_fin_del_contrato",
    "tipodocproveedor",
    "documento_proveedor",
    "proveedor_adjudicado",
    "es_pyme",
    "valor_del_contrato",
    "valor_pagado",
    "valor_facturado",
    "dias_adicionados",
    "urlproceso",
])

SECOP_INTEGRATED_SELECT = ",".join([
    "origen",
    "numero_del_contrato",
    "numero_de_proceso",
    "nombre_de_la_entidad",
    "nit_de_la_entidad",
    "departamento_entidad",
    "municipio_entidad",
    "nivel_entidad",
    "estado_del_proceso",
    "modalidad_de_contrataci_n",
    "tipo_de_contrato",
    "objeto_a_contratar",
    "objeto_del_proceso",
    "fecha_de_firma_del_contrato",
    "fecha_inicio_ejecuci_n",
    "fecha_fin_ejecuci_n",
    "tipo_documento_proveedor",
    "documento_proveedor",
    "nom_raz_social_contratista",
    "valor_contrato",
    "url_contrato",
])


def _parse_iso_date(raw: Optional[str]) -> Optional[str]:
    if not raw or raw.strip() in ("", "No Definido"):
        return None
    text = raw.strip()
    if "T" in text:
        return text.split("T")[0]
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return text[:10]
    return None


def _parse_int(raw: Any) -> Optional[int]:
    if raw is None or raw == "":
        return None
    try:
        return int(float(str(raw).strip()))
    except (ValueError, TypeError):
        return None


def _parse_bool(raw: Any) -> Optional[bool]:
    if raw is None:
        return None
    text = str(raw).strip().lower()
    if text in ("si", "sí", "true", "1", "yes"):
        return True
    if text in ("no", "false", "0"):
        return False
    return None


def normalize_secop2_row(row: Dict[str, Any], fetched_at: str) -> Dict[str, Any]:
    val = parse_cop_amount(row.get("valor_del_contrato"))
    paid = parse_cop_amount(row.get("valor_pagado")) if row.get("valor_pagado") is not None else None
    signed = _parse_iso_date(row.get("fecha_de_firma"))
    return {
        "contract_id": str(row.get("id_contrato") or row.get("referencia_del_contrato") or ""),
        "reference": row.get("referencia_del_contrato") or row.get("id_contrato"),
        "process_id": row.get("proceso_de_compra"),
        "source_system": "SECOP_II",
        "source_dataset": COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
        "entity_name": (row.get("nombre_entidad") or "Sin nombre").strip(),
        "entity_nit": normalize_document_number(row.get("nit_entidad")),
        "department": row.get("departamento") or None,
        "municipality": row.get("ciudad") or None,
        "entity_order": row.get("orden") or None,
        "sector": row.get("sector") or None,
        "contractor_doc_type": row.get("tipodocproveedor") or None,
        "contractor_doc": normalize_document_number(row.get("documento_proveedor")),
        "contractor_name": (row.get("proveedor_adjudicado") or "Sin nombre").strip(),
        "is_pyme": _parse_bool(row.get("es_pyme")),
        "status": row.get("estado_contrato") or None,
        "modality": row.get("modalidad_de_contratacion") or None,
        "contract_type": row.get("tipo_de_contrato") or None,
        "unspsc_code": row.get("codigo_de_categoria_principal") or None,
        "object_description": row.get("objeto_del_contrato") or row.get("descripcion_del_proceso") or None,
        "contract_value_cop": val,
        "paid_value_cop": paid,
        "is_lte_200m_cop": val <= THRESHOLD_200M_COP,
        "signed_at": signed,
        "signed_year": int(signed[:4]) if signed and signed[:4].isdigit() else None,
        "start_date": _parse_iso_date(row.get("fecha_de_inicio_del_contrato")),
        "end_date": _parse_iso_date(row.get("fecha_de_fin_del_contrato")),
        "days_added": _parse_int(row.get("dias_adicionados")),
        "additions_count": 0,
        "additions": [],
        "source_url": extract_socrata_url(row.get("urlproceso")),
        "fetched_at": fetched_at,
    }


def normalize_integrated_row(row: Dict[str, Any], fetched_at: str) -> Dict[str, Any]:
    val = parse_cop_amount(row.get("valor_contrato"))
    signed = _parse_iso_date(row.get("fecha_de_firma_del_contrato"))
    raw_origin = str(row.get("origen") or "SECOP I").upper()
    source_system = "SECOP_II" if "II" in raw_origin else "SECOP_I"
    contract_ref = row.get("numero_del_contrato") or row.get("numero_de_proceso") or ""
    return {
        "contract_id": str(contract_ref),
        "reference": row.get("numero_del_contrato"),
        "process_id": row.get("numero_de_proceso"),
        "source_system": source_system,
        "source_dataset": COLOMBIA_DATASETS["secop_integrated"].dataset_id,
        "entity_name": (row.get("nombre_de_la_entidad") or "Sin nombre").strip(),
        "entity_nit": normalize_document_number(row.get("nit_de_la_entidad")),
        "department": row.get("departamento_entidad") or None,
        "municipality": row.get("municipio_entidad") or None,
        "entity_order": row.get("nivel_entidad") or None,
        "sector": None,
        "contractor_doc_type": row.get("tipo_documento_proveedor") or None,
        "contractor_doc": normalize_document_number(row.get("documento_proveedor")),
        "contractor_name": (row.get("nom_raz_social_contratista") or "Sin nombre").strip(),
        "is_pyme": None,
        "status": row.get("estado_del_proceso") or None,
        "modality": row.get("modalidad_de_contrataci_n") or None,
        "contract_type": row.get("tipo_de_contrato") or None,
        "unspsc_code": None,
        "object_description": row.get("objeto_del_proceso") or row.get("objeto_a_contratar") or None,
        "contract_value_cop": val,
        "paid_value_cop": None,
        "is_lte_200m_cop": val <= THRESHOLD_200M_COP,
        "signed_at": signed,
        "signed_year": int(signed[:4]) if signed and signed[:4].isdigit() else None,
        "start_date": _parse_iso_date(row.get("fecha_inicio_ejecuci_n")),
        "end_date": _parse_iso_date(row.get("fecha_fin_ejecuci_n")),
        "days_added": None,
        "additions_count": 0,
        "additions": [],
        "source_url": extract_socrata_url(row.get("url_contrato")),
        "fetched_at": fetched_at,
    }


def deduplicate_contracts(
    secop2_contracts: List[Dict[str, Any]],
    integrated_contracts: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Merge SECOP II (richer schema) with SECOP Integrado (captures SECOP I) without duplicates."""
    seen_keys = set()
    merged: List[Dict[str, Any]] = []

    for c in secop2_contracts:
        keys = {
            (c.get("contract_id") or "").strip().upper(),
            (c.get("reference") or "").strip().upper(),
        }
        keys.discard("")
        seen_keys.update(keys)
        merged.append(c)

    for c in integrated_contracts:
        cid = (c.get("contract_id") or "").strip().upper()
        ref = (c.get("reference") or "").strip().upper()
        if (cid and cid in seen_keys) or (ref and ref in seen_keys):
            continue
        if cid:
            seen_keys.add(cid)
        if ref:
            seen_keys.add(ref)
        merged.append(c)

    # Sort newest signed date first, then highest value
    merged.sort(
        key=lambda x: (x.get("signed_at") or "0000-00-00", x.get("contract_value_cop") or Decimal("0")),
        reverse=True,
    )
    return merged


class SecopContractsConnector:
    """Queries SECOP II Contratos, SECOP Integrado (I & II), and SECOP II Adiciones."""

    def __init__(self, socrata: Optional[SocrataClient] = None) -> None:
        self.socrata = socrata or SocrataClient()

    async def fetch_additions_for_contracts(self, contract_ids: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Fetch real modifications/additions from cb9c-h8sn for a batch of SECOP II contract IDs."""
        clean_ids = [sanitize_soql_literal(cid) for cid in contract_ids if cid and cid.strip()]
        if not clean_ids:
            return {}

        grouped: Dict[str, List[Dict[str, Any]]] = {}
        # Batch in chunks of 40 IDs to keep SoQL query URLs well within HTTP limits
        batch_size = 40
        tasks = []
        for i in range(0, min(len(clean_ids), 200), batch_size):
            chunk = clean_ids[i : i + batch_size]
            in_list = ",".join(f"'{cid}'" for cid in chunk)
            tasks.append(
                self.socrata.query(
                    dataset_id=COLOMBIA_DATASETS["secop2_additions"].dataset_id,
                    where=f"id_contrato in({in_list})",
                    order="fecharegistro DESC",
                    limit=1000,
                )
            )

        batches = await asyncio.gather(*tasks, return_exceptions=True)
        for batch in batches:
            if isinstance(batch, Exception):
                continue
            for row in batch:
                cid = str(row.get("id_contrato") or "")
                if not cid:
                    continue
                grouped.setdefault(cid, []).append(
                    {
                        "addition_id": str(row.get("identificador") or ""),
                        "contract_id": cid,
                        "addition_type": row.get("tipo") or "Modificación",
                        "description": row.get("descripcion") or "",
                        "registered_at": _parse_iso_date(row.get("fecharegistro")),
                    }
                )
        return grouped

    async def search_by_document(
        self,
        document: str,
        include_secop1: bool = True,
        include_additions: bool = True,
        limit_per_source: int = 300,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Search contracts strictly by normalized Cédula or NIT (never by name similarity)."""
        doc_clean = normalize_document_number(document, strip_nit_dv=True)
        doc_full = normalize_document_number(document, strip_nit_dv=False)
        if not doc_clean:
            return [], []

        doc_variants = sorted({doc_clean, doc_full} - {""})
        safe_variants = [sanitize_soql_literal(d) for d in doc_variants]
        where_doc = " OR ".join(f"documento_proveedor='{v}'" for v in safe_variants)

        fetched_at = datetime.now(timezone.utc).isoformat()
        sources_meta: List[Dict[str, Any]] = []

        # Query SECOP II Contratos + SECOP Integrado in parallel
        tasks = [
            self.socrata.query(
                dataset_id=COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
                select=SECOP2_CONTRACTS_SELECT,
                where=where_doc,
                order="fecha_de_firma DESC",
                limit=limit_per_source,
            )
        ]
        if include_secop1:
            tasks.append(
                self.socrata.query(
                    dataset_id=COLOMBIA_DATASETS["secop_integrated"].dataset_id,
                    select=SECOP_INTEGRATED_SELECT,
                    where=f"({where_doc}) AND origen='SECOP I'",
                    order="fecha_de_firma_del_contrato DESC",
                    limit=limit_per_source,
                )
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        secop2_raw = results[0] if not isinstance(results[0], Exception) else []
        sources_meta.append(
            {
                "dataset_id": COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
                "name": COLOMBIA_DATASETS["secop2_contracts"].name,
                "status": "ERROR" if isinstance(results[0], Exception) else "OK",
                "error": str(results[0]) if isinstance(results[0], Exception) else None,
                "records_fetched": len(secop2_raw),
                "fetched_at": fetched_at,
            }
        )

        integrated_raw: List[Dict[str, Any]] = []
        if include_secop1 and len(results) > 1:
            integrated_raw = results[1] if not isinstance(results[1], Exception) else []
            sources_meta.append(
                {
                    "dataset_id": COLOMBIA_DATASETS["secop_integrated"].dataset_id,
                    "name": f"{COLOMBIA_DATASETS['secop_integrated'].name} (SECOP I)",
                    "status": "ERROR" if isinstance(results[1], Exception) else "OK",
                    "error": str(results[1]) if isinstance(results[1], Exception) else None,
                    "records_fetched": len(integrated_raw),
                    "fetched_at": fetched_at,
                }
            )

        secop2_norm = [normalize_secop2_row(r, fetched_at) for r in secop2_raw]
        integrated_norm = [normalize_integrated_row(r, fetched_at) for r in integrated_raw]
        merged = deduplicate_contracts(secop2_norm, integrated_norm)

        if include_additions and secop2_norm:
            s2_ids = [c["contract_id"] for c in secop2_norm if c.get("contract_id")]
            additions_map = await self.fetch_additions_for_contracts(s2_ids)
            total_adds = 0
            for c in merged:
                if c["source_system"] == "SECOP_II":
                    adds = additions_map.get(c["contract_id"], [])
                    c["additions"] = adds
                    c["additions_count"] = len(adds)
                    total_adds += len(adds)
            sources_meta.append(
                {
                    "dataset_id": COLOMBIA_DATASETS["secop2_additions"].dataset_id,
                    "name": COLOMBIA_DATASETS["secop2_additions"].name,
                    "status": "OK",
                    "error": None,
                    "records_fetched": total_adds,
                    "fetched_at": fetched_at,
                }
            )

        return merged, sources_meta
