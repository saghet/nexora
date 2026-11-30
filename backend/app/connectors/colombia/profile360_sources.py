"""Official Colombia connectors for NEXORA PROFILE 360 (RUES, Supersociedades, DAFP PEP, SECOP Fines, PGN SIRI)."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
import re
from typing import Any, Dict, List, Optional

from app.connectors.base import (
    extract_socrata_url,
    normalize_document_number,
    parse_cop_amount,
    sanitize_soql_literal,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient

OFFICIAL_MANUAL_PORTALS = [
    {
        "source_name": "Procuraduría General de la Nación — WebCert (SIRI Tiempo Real)",
        "status": "MANUAL_OFFICIAL_LINK",
        "reason": "Portal protegido por CAPTCHA. El certificado ordinario/especial con validez jurídica debe consultarse directamente en la sede electrónica oficial.",
        "official_url": "https://apps.procuraduria.gov.co/webcert/inicio.aspx",
    },
    {
        "source_name": "Contraloría General de la República — Boletín de Responsables Fiscales (SIBOR)",
        "status": "MANUAL_OFFICIAL_LINK",
        "reason": "No existe API pública activa (dataset abierto obsoleto desde 2022) y el portal oficial exige validación CAPTCHA.",
        "official_url": "https://cfiscal.contraloria.gov.co/Certificados/CertificadoPersonaNatural.aspx",
    },
    {
        "source_name": "Confecámaras — RUES / RUP Completo",
        "status": "MANUAL_OFFICIAL_LINK",
        "reason": "El extracto abierto (c82u-588k) es mensual y no incluye representantes legales ni detalle financiero del RUP. Para plena prueba consulte el certificado oficial.",
        "official_url": "https://www.rues.org.co/",
    },
    {
        "source_name": "Superintendencia de Sociedades — SIIS (Insolvencia y Vigilancia)",
        "status": "MANUAL_OFFICIAL_LINK",
        "reason": "Los procesos activos de insolvencia, reorganización y liquidación judicial no cuentan con API Socrata abierta.",
        "official_url": "https://siis.ia.supersociedades.gov.co/",
    },
]


def is_document_query(query: str) -> bool:
    """Return True if user input looks like a Cédula or NIT rather than a name."""
    cleaned = query.strip()
    if not cleaned:
        return False
    # Allow digits, dots, hyphens, spaces (e.g., 900.123.456-7 or 79123456)
    return bool(re.fullmatch(r"[0-9.\-\s]{4,25}", cleaned))


def filter_exact_siri_matches(rows: List[Dict[str, Any]], target_doc_digits: str) -> List[Dict[str, Any]]:
    """Filter PGN SIRI rows ensuring exact normalized match despite trailing spaces in iaeu-rcn6."""
    matched: List[Dict[str, Any]] = []
    for r in rows:
        raw_id = str(r.get("numero_identificacion") or "")
        if normalize_document_number(raw_id) == target_doc_digits:
            matched.append(
                {
                    "numero_siri": r.get("numero_siri"),
                    "tipo_inhabilidad": r.get("tipo_inhabilidad"),
                    "calidad_persona": r.get("calidad_persona"),
                    "sanciones": r.get("sanciones"),
                    "duracion": " ".join(
                        p
                        for p in [
                            f"{r.get('duracion_anos')} años" if r.get("duracion_anos") else "",
                            f"{r.get('duracion_mes')} meses" if r.get("duracion_mes") else "",
                            f"{r.get('duracion_dias')} días" if r.get("duracion_dias") else "",
                        ]
                        if p
                    )
                    or "No especificada",
                    "autoridad": r.get("autoridad"),
                    "fecha_efectos_juridicos": r.get("fecha_efectos_juridicos"),
                    "entidad_sancionado": r.get("entidad_sancionado"),
                    "numero_proceso": str(r.get("numero_proceso") or "").strip(),
                }
            )
    return matched


class Profile360SourcesConnector:
    def __init__(self, socrata: Optional[SocrataClient] = None) -> None:
        self.socrata = socrata or SocrataClient()

    async def fetch_rues_by_document(self, doc_variants: List[str]) -> Dict[str, Any]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["rues_open"].dataset_id
        safe = [sanitize_soql_literal(d) for d in doc_variants]
        where = " OR ".join(f"numero_identificacion='{d}'" for d in safe)
        try:
            rows = await self.socrata.query(dataset_id=ds_id, where=where, limit=10)
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_secop_supplier_by_document(self, doc_variants: List[str]) -> Dict[str, Any]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["secop2_suppliers"].dataset_id
        safe = [sanitize_soql_literal(d) for d in doc_variants]
        where = " OR ".join(f"nit='{d}'" for d in safe)
        try:
            rows = await self.socrata.query(
                dataset_id=ds_id,
                select=(
                    "codigo,nombre,nit,es_entidad,es_grupo,esta_activa,fecha_creacion,"
                    "codigo_categoria_principal,descripcion_categoria_principal,"
                    "departamento,municipio,sitio_web,tipo_empresa,espyme,tama_o_entidad"
                ),
                where=where,
                limit=5,
            )
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_supersociedades_top10k(self, doc_clean: str) -> Dict[str, Any]:
        """Query Supersociedades Top 10.000 Empresas (6cat-2gcs). Handles both '899999068' and '899999068.00'."""
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["supersociedades_top10k"].dataset_id
        safe = sanitize_soql_literal(doc_clean)
        where = f"nit='{safe}' OR nit='{safe}.00'"
        try:
            rows = await self.socrata.query(dataset_id=ds_id, where=where, order="a_o_de_corte DESC", limit=10)
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_dafp_pep(self, doc_variants: List[str]) -> Dict[str, Any]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["dafp_pep"].dataset_id
        safe = [sanitize_soql_literal(d) for d in doc_variants]
        where = " OR ".join(f"numero_documento='{d}'" for d in safe)
        try:
            rows = await self.socrata.query(dataset_id=ds_id, where=where, limit=20)
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_pgn_siri_open(self, doc_clean: str) -> Dict[str, Any]:
        """Query PGN SIRI open dataset (iaeu-rcn6) with prefix search + exact Python stripped match."""
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["pgn_siri_open"].dataset_id
        safe = sanitize_soql_literal(doc_clean)
        try:
            raw_rows = await self.socrata.query(
                dataset_id=ds_id,
                where=f"starts_with(numero_identificacion, '{safe}')",
                limit=50,
            )
            exact_rows = filter_exact_siri_matches(raw_rows, doc_clean)
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": exact_rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_secop2_fines(self, supplier_codes: List[str]) -> Dict[str, Any]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["secop2_fines"].dataset_id
        clean_codes = [sanitize_soql_literal(c) for c in supplier_codes if c]
        if not clean_codes:
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": None}
        where = " OR ".join(f"as_codigo_proveedor_objeto='{c}'" for c in clean_codes)
        try:
            rows = await self.socrata.query(dataset_id=ds_id, where=where, limit=50)
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": rows, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def fetch_related_opportunities(self, entity_nits: List[str], limit: int = 12) -> Dict[str, Any]:
        """Fetch recent published procurement processes from entities where the subject has contracted."""
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["secop2_processes"].dataset_id
        clean_nits = [sanitize_soql_literal(n) for n in entity_nits[:6] if n]
        if not clean_nits:
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": None}
        in_clause = ",".join(f"'{n}'" for n in clean_nits)
        try:
            rows = await self.socrata.query(
                dataset_id=ds_id,
                select=(
                    "id_del_proceso,referencia_del_proceso,entidad,nit_entidad,"
                    "departamento_entidad,ciudad_entidad,nombre_del_procedimiento,"
                    "fase,estado_del_procedimiento,precio_base,modalidad_de_contratacion,"
                    "fecha_de_publicacion_del,urlproceso"
                ),
                where=f"nit_entidad in({in_clause}) AND estado_de_apertura_del_proceso='Abierto'",
                order="fecha_de_publicacion_del DESC",
                limit=limit,
            )
            normalized = [
                {
                    "process_id": r.get("id_del_proceso") or r.get("referencia_del_proceso") or "",
                    "entity_name": r.get("entidad") or "",
                    "entity_nit": normalize_document_number(r.get("nit_entidad")),
                    "department": r.get("departamento_entidad"),
                    "municipality": r.get("ciudad_entidad"),
                    "title": r.get("nombre_del_procedimiento") or "Proceso sin título",
                    "phase": r.get("fase"),
                    "status": r.get("estado_del_procedimiento"),
                    "modality": r.get("modalidad_de_contratacion"),
                    "base_price_cop": parse_cop_amount(r.get("precio_base")),
                    "published_at": str(r.get("fecha_de_publicacion_del") or "")[:10] or None,
                    "source_url": extract_socrata_url(r.get("urlproceso")),
                }
                for r in rows
            ]
            return {"status": "OK", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": normalized, "error": None}
        except Exception as exc:
            return {"status": "ERROR", "dataset_id": ds_id, "fetched_at": fetched_at, "rows": [], "error": str(exc)}

    async def search_nominal_candidates(self, name_query: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Search RUES and SECOP II Suppliers by name — ALWAYS returned as UNVERIFIED candidates."""
        safe = sanitize_soql_literal(name_query.upper())
        if len(safe) < 3:
            return []

        rues_task = self.socrata.query(
            dataset_id=COLOMBIA_DATASETS["rues_open"].dataset_id,
            select="numero_identificacion,razon_social,clase_identificacion,camara_comercio,estado_matricula,tipo_sociedad",
            q=safe,
            limit=limit,
        )
        secop_task = self.socrata.query(
            dataset_id=COLOMBIA_DATASETS["secop2_suppliers"].dataset_id,
            select="nit,nombre,departamento,municipio,tipo_empresa,esta_activa",
            q=safe,
            limit=limit,
        )

        results = await asyncio.gather(rues_task, secop_task, return_exceptions=True)
        candidates: Dict[str, Dict[str, Any]] = {}

        if not isinstance(results[0], Exception):
            for r in results[0]:
                doc = normalize_document_number(r.get("numero_identificacion"), strip_nit_dv=True)
                if not doc:
                    continue
                candidates[doc] = {
                    "document_normalized": doc,
                    "name": (r.get("razon_social") or "").strip(),
                    "doc_type": r.get("clase_identificacion") or "Documento",
                    "location": r.get("camara_comercio") or "",
                    "status": r.get("estado_matricula") or "No reportado",
                    "source": "RUES Abierto (c82u-588k)",
                    "match_classification": "NOMINAL_MATCH_UNVERIFIED",
                }

        if not isinstance(results[1], Exception):
            for r in results[1]:
                doc = normalize_document_number(r.get("nit"), strip_nit_dv=True)
                if not doc or doc in candidates:
                    continue
                candidates[doc] = {
                    "document_normalized": doc,
                    "name": (r.get("nombre") or "").strip(),
                    "doc_type": r.get("tipo_empresa") or "Proveedor SECOP II",
                    "location": " · ".join(p for p in [r.get("departamento"), r.get("municipio")] if p),
                    "status": "ACTIVO" if str(r.get("esta_activa")).lower() in ("si", "sí", "true") else "Registrado",
                    "source": "SECOP II Proveedores (qmzu-gj57)",
                    "match_classification": "NOMINAL_MATCH_UNVERIFIED",
                }

        return list(candidates.values())[:limit]
