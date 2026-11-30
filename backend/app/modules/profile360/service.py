"""NEXORA PROFILE 360 consolidation service — deterministic multi-source fusion."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.connectors.base import extract_socrata_url, normalize_document_number
from app.connectors.colombia.profile360_sources import (
    OFFICIAL_MANUAL_PORTALS,
    Profile360SourcesConnector,
    is_document_query,
)
from app.connectors.colombia.secop_contracts import SecopContractsConnector
from app.modules.contracts.service import build_contracts_response


def _infer_person_type(
    doc_clean: str,
    rues_rows: List[Dict[str, Any]],
    supplier_rows: List[Dict[str, Any]],
    contracts: List[Dict[str, Any]],
) -> str:
    if rues_rows:
        cat = str(rues_rows[0].get("categoria_matricula") or "").upper()
        org = str(rues_rows[0].get("organizacion_juridica") or "").upper()
        clase = str(rues_rows[0].get("clase_identificacion") or "").upper()
        if "JURIDICA" in org or "SOCIEDAD" in org or "NIT" in clase or "PERSONA JUR" in cat:
            return "Persona Jurídica"
        if "NATURAL" in org or "CEDULA" in clase or "PERSONA NATURAL" in cat:
            return "Persona Natural"
    if supplier_rows:
        tipo = str(supplier_rows[0].get("tipo_empresa") or "").upper()
        if "NATURAL" in tipo:
            return "Persona Natural"
        if tipo:
            return "Persona Jurídica"
    if contracts:
        dt = str(contracts[0].get("contractor_doc_type") or "").upper()
        if "NIT" in dt:
            return "Persona Jurídica"
        if "CÉDULA" in dt or "CEDULA" in dt:
            return "Persona Natural"
    if len(doc_clean) == 9 and doc_clean.startswith(("8", "9")):
        return "Probable Persona Jurídica (NIT)"
    return "No determinado en fuentes consultadas"


async def resolve_profile_query(query: str) -> Dict[str, Any]:
    """Determine whether query is a document (exact 360) or a name (nominal candidates only)."""
    cleaned = query.strip()
    if is_document_query(cleaned):
        doc_norm = normalize_document_number(cleaned, strip_nit_dv=True)
        return {
            "mode": "DOCUMENT",
            "document_normalized": doc_norm,
            "match_policy": "EXACT_NORMALIZED_DOCUMENT_ONLY",
            "candidates": [],
        }

    connector = Profile360SourcesConnector()
    candidates = await connector.search_nominal_candidates(cleaned, limit=15)
    return {
        "mode": "NOMINAL_CANDIDATES",
        "query": cleaned,
        "match_policy": "NOMINAL_MATCH_UNVERIFIED",
        "warning": (
            "NEXORA nunca asocia personas únicamente por similitud de nombres. "
            "Selecciona la identificación exacta para consolidar el Perfil 360."
        ),
        "candidates": candidates,
    }


async def build_profile_360(document: str) -> Dict[str, Any]:
    """Consolidate full 360 profile strictly by normalized Cédula or NIT."""
    generated_at = datetime.now(timezone.utc).isoformat()
    doc_clean = normalize_document_number(document, strip_nit_dv=True)
    doc_full = normalize_document_number(document, strip_nit_dv=False)
    doc_variants = sorted({doc_clean, doc_full} - {""})

    p360_conn = Profile360SourcesConnector()
    contracts_conn = SecopContractsConnector()

    # Phase A: parallel fetch across all official open sources
    (
        rues_res,
        supplier_res,
        super_res,
        pep_res,
        siri_res,
        contracts_tuple,
    ) = await asyncio.gather(
        p360_conn.fetch_rues_by_document(doc_variants),
        p360_conn.fetch_secop_supplier_by_document(doc_variants),
        p360_conn.fetch_supersociedades_top10k(doc_clean),
        p360_conn.fetch_dafp_pep(doc_variants),
        p360_conn.fetch_pgn_siri_open(doc_clean),
        contracts_conn.search_by_document(document=document, include_secop1=True, include_additions=True),
    )

    all_contracts, contract_sources = contracts_tuple
    contracts_bundle = build_contracts_response(
        document=document,
        all_contracts=all_contracts,
        filtered_contracts=all_contracts,
        sources_meta=contract_sources,
    )

    # Phase B: dependent queries (SECOP II fines by supplier code + related open processes by contracting entity NITs)
    supplier_codes = [str(r.get("codigo")) for r in supplier_res["rows"] if r.get("codigo")]
    entity_nits = list(
        dict.fromkeys(c["entity_nit"] for c in all_contracts if c.get("entity_nit"))
    )

    fines_res, opps_res = await asyncio.gather(
        p360_conn.fetch_secop2_fines(supplier_codes),
        p360_conn.fetch_related_opportunities(entity_nits, limit=10),
    )

    # 1. IDENTIFICATION
    primary_name = (
        (rues_res["rows"][0].get("razon_social") if rues_res["rows"] else None)
        or (supplier_res["rows"][0].get("nombre") if supplier_res["rows"] else None)
        or (super_res["rows"][0].get("raz_n_social") if super_res["rows"] else None)
        or (contracts_bundle["contractor_names_observed"][0] if contracts_bundle["contractor_names_observed"] else None)
        or (pep_res["rows"][0].get("nombre_pep") if pep_res["rows"] else None)
        or "Sin registros oficiales encontrados"
    )
    person_type = _infer_person_type(doc_clean, rues_res["rows"], supplier_res["rows"], all_contracts)

    sources_consulted = [
        {"name": "RUES Abierto (Confecámaras)", "dataset_id": rues_res["dataset_id"], "status": rues_res["status"], "records": len(rues_res["rows"]), "fetched_at": rues_res["fetched_at"]},
        {"name": "SECOP II Proveedores", "dataset_id": supplier_res["dataset_id"], "status": supplier_res["status"], "records": len(supplier_res["rows"]), "fetched_at": supplier_res["fetched_at"]},
        {"name": "Supersociedades 10.000 Empresas", "dataset_id": super_res["dataset_id"], "status": super_res["status"], "records": len(super_res["rows"]), "fetched_at": super_res["fetched_at"]},
        {"name": "DAFP Personas Expuestas Políticamente (PEP)", "dataset_id": pep_res["dataset_id"], "status": pep_res["status"], "records": len(pep_res["rows"]), "fetched_at": pep_res["fetched_at"]},
        {"name": "PGN Antecedentes SIRI (Abierto)", "dataset_id": siri_res["dataset_id"], "status": siri_res["status"], "records": len(siri_res["rows"]), "fetched_at": siri_res["fetched_at"]},
        {"name": "SECOP II Multas y Sanciones", "dataset_id": fines_res["dataset_id"], "status": fines_res["status"], "records": len(fines_res["rows"]), "fetched_at": fines_res["fetched_at"]},
        *[
            {"name": s["name"], "dataset_id": s["dataset_id"], "status": s["status"], "records": s["records_fetched"], "fetched_at": s["fetched_at"]}
            for s in contract_sources
        ],
    ]

    # 2. BUSINESS INFO
    rues_primary = rues_res["rows"][0] if rues_res["rows"] else None
    sup_primary = supplier_res["rows"][0] if supplier_res["rows"] else None
    business_info = {
        "evidence_status": "CONFIRMED_OFFICIAL" if (rues_primary or sup_primary or super_res["rows"]) else "NOT_AVAILABLE",
        "rues_registry": (
            {
                "razon_social": rues_primary.get("razon_social"),
                "camara_comercio": rues_primary.get("camara_comercio"),
                "matricula": rues_primary.get("matricula"),
                "estado_matricula": rues_primary.get("estado_matricula"),
                "ultimo_ano_renovado": rues_primary.get("ultimo_ano_renovado"),
                "ciiu_principal": rues_primary.get("cod_ciiu_act_econ_pri"),
                "tipo_sociedad": rues_primary.get("tipo_sociedad"),
                "organizacion_juridica": rues_primary.get("organizacion_juridica"),
                "inscripcion_rup": rues_primary.get("inscripcion_proponente") or "No reportado en extracto abierto",
                "fecha_actualizacion": rues_primary.get("fecha_actualizacion"),
                "source_dataset": "c82u-588k",
            }
            if rues_primary
            else None
        ),
        "secop_supplier": (
            {
                "codigo_secop": sup_primary.get("codigo"),
                "nombre": sup_primary.get("nombre"),
                "esta_activa": sup_primary.get("esta_activa"),
                "tipo_empresa": sup_primary.get("tipo_empresa"),
                "es_pyme": sup_primary.get("espyme"),
                "categoria_principal": sup_primary.get("descripcion_categoria_principal"),
                "departamento": sup_primary.get("departamento"),
                "municipio": sup_primary.get("municipio"),
                "sitio_web": sup_primary.get("sitio_web"),
                "source_dataset": "qmzu-gj57",
            }
            if sup_primary
            else None
        ),
        "supersociedades_financials": [
            {
                "ano_corte": str(r.get("a_o_de_corte") or "").replace(".00", ""),
                "supervisor": r.get("supervisor"),
                "macrosector": r.get("macrosector"),
                "ciiu": r.get("ciiu"),
                "ingresos_operacionales_raw": r.get("ingresos_operacionales"),
                "ganancia_perdida_raw": r.get("ganancia_p_rdida"),
                "total_activos_raw": r.get("total_activos"),
                "total_pasivos_raw": r.get("total_pasivos"),
                "total_patrimonio_raw": r.get("total_patrimonio"),
                "source_dataset": "6cat-2gcs",
            }
            for r in super_res["rows"]
        ],
    }

    # 4. VERIFICATIONS (Strict separation of confirmed vs open-data coincidence vs manual link)
    verifications = {
        "checked_at_utc": generated_at,
        "secop2_fines": {
            "source": "Colombia Compra Eficiente — SECOP II Multas y Sanciones (it5q-hg94)",
            "status": "OPEN_DATA_COINCIDENCE" if fines_res["rows"] else "NO_RECORDS_FOUND",
            "count": len(fines_res["rows"]),
            "records": [
                {
                    "id_contrato": r.get("id_contrato"),
                    "entidad": r.get("nombre_entidad_creadora"),
                    "tipo_sancion": r.get("tipo_de_sancion"),
                    "valor": r.get("valor"),
                    "estado": r.get("estado"),
                    "fecha_evento": r.get("fecha_evento"),
                    "numero_acto": r.get("numero_de_acto"),
                }
                for r in fines_res["rows"]
            ],
            "legal_note": "Información reportada en Datos Abiertos SECOP II. Validar acto administrativo ejecutoriado en el expediente oficial.",
        },
        "pgn_siri_open": {
            "source": "Procuraduría General de la Nación — Antecedentes SIRI Datos Abiertos (iaeu-rcn6)",
            "status": "OPEN_DATA_COINCIDENCE" if siri_res["rows"] else "NO_RECORDS_FOUND",
            "count": len(siri_res["rows"]),
            "records": siri_res["rows"],
            "legal_note": (
                "COINCIDENCIA INFORMATIVA EN DATOS ABIERTOS (NO sustituye el Certificado Oficial de Antecedentes de la PGN). "
                "Debe validarse en WebCert antes de tomar decisiones jurídicas o contractuales (Ley 1581 de 2012)."
            ),
        },
        "dafp_pep": {
            "source": "Departamento Administrativo de la Función Pública — PEP (3qxn-uc22)",
            "status": "CONFIRMED_OFFICIAL" if pep_res["rows"] else "NO_RECORDS_FOUND",
            "count": len(pep_res["rows"]),
            "records": [
                {
                    "nombre": r.get("nombre_pep"),
                    "cargo": r.get("denominacion_cargo"),
                    "entidad": r.get("nombre_entidad"),
                    "fecha_vinculacion": str(r.get("fecha_vinculacion") or "")[:10],
                    "fecha_desvinculacion": r.get("fecha_desvinculacion"),
                    "enlace_sigep": extract_socrata_url(r.get("enlace_hoja_vida_sigep")),
                }
                for r in pep_res["rows"]
            ],
            "legal_note": "Registro público oficial de Personas Expuestas Políticamente (Decreto 830 de 2021).",
        },
        "official_manual_portals": OFFICIAL_MANUAL_PORTALS,
    }

    # 6. DETERMINISTIC ANALYSIS (Ready for Phase 7 NEXORA AI enrichment)
    summary = contracts_bundle["summary"]
    top_entity = contracts_bundle["by_entity"][0] if contracts_bundle["by_entity"] else None
    total_val: Decimal = summary["total_value_cop"]
    concentration_pct = (
        round(float((top_entity["total_value_cop"] / total_val) * 100), 1)
        if top_entity and total_val > 0
        else 0.0
    )

    deterministic_highlights: List[Dict[str, str]] = []
    if summary["total_contracts"] > 0:
        deterministic_highlights.append(
            {
                "finding": (
                    f"Se identificaron {summary['total_contracts']} contratos oficiales por un valor acumulado de "
                    f"${int(total_val):,} COP con {summary['distinct_entities_count']} entidad(es) estatal(es)."
                ),
                "source_ref": "SECOP II (jbjy-vk9h) / SECOP Integrado (rpmr-utcd)",
            }
        )
        if top_entity:
            deterministic_highlights.append(
                {
                    "finding": (
                        f"Principal entidad contratante: {top_entity['label']} "
                        f"({top_entity['count']} contratos, {concentration_pct}% del valor contratado)."
                    ),
                    "source_ref": "SECOP II / Integrado",
                }
            )
        if summary["lte_200m_count"] > 0:
            deterministic_highlights.append(
                {
                    "finding": f"{summary['lte_200m_count']} contratos son iguales o inferiores a $200.000.000 COP.",
                    "source_ref": "Cálculo determinístico NEXORA",
                }
            )
    else:
        deterministic_highlights.append(
            {
                "finding": "No se encontraron contratos registrados bajo esta identificación en SECOP II ni SECOP I.",
                "source_ref": "jbjy-vk9h / rpmr-utcd",
            }
        )

    if rues_primary:
        deterministic_highlights.append(
            {
                "finding": (
                    f"Registro Mercantil en Cámara de Comercio de {rues_primary.get('camara_comercio')}: "
                    f"Estado {rues_primary.get('estado_matricula')} (Último año renovado: {rues_primary.get('ultimo_ano_renovado')})."
                ),
                "source_ref": "RUES Abierto (c82u-588k)",
            }
        )
    if pep_res["rows"]:
        deterministic_highlights.append(
            {
                "finding": f"Registra {len(pep_res['rows'])} vinculación(es) en el listado oficial de Personas Expuestas Políticamente (PEP).",
                "source_ref": "DAFP PEP (3qxn-uc22)",
            }
        )
    if siri_res["rows"] or fines_res["rows"]:
        deterministic_highlights.append(
            {
                "finding": (
                    f"Se detectaron coincidencias informativas en fuentes de control "
                    f"(SIRI abierto: {len(siri_res['rows'])}, Multas SECOP II: {len(fines_res['rows'])}). "
                    "Requiere validación con certificado oficial."
                ),
                "source_ref": "iaeu-rcn6 / it5q-hg94",
            }
        )

    return {
        "generated_at_utc": generated_at,
        "match_policy": "EXACT_NORMALIZED_DOCUMENT_ONLY",
        "identification": {
            "document_normalized": doc_clean,
            "primary_name": primary_name,
            "person_type": person_type,
            "observed_names": contracts_bundle["contractor_names_observed"],
            "sources_consulted": sources_consulted,
        },
        "business_info": business_info,
        "contract_history": {
            "summary": summary,
            "by_entity": contracts_bundle["by_entity"][:8],
            "by_year": contracts_bundle["by_year"],
            "by_modality": contracts_bundle["by_modality"][:6],
            "recent_contracts": contracts_bundle["contracts"][:20],
        },
        "verifications": verifications,
        "opportunities": {
            "status": "CONFIRMED_OFFICIAL" if opps_res["rows"] else "NO_RECORDS_FOUND",
            "related_open_processes": opps_res["rows"],
            "source_dataset": opps_res["dataset_id"],
        },
        "analysis": {
            "engine_mode": "DETERMINISTIC_VERIFIED",
            "top_entity_concentration_pct": concentration_pct,
            "highlights": deterministic_highlights,
            "ai_summary_status": "Disponible en Fase 7 (NEXORA AI)",
        },
    }
