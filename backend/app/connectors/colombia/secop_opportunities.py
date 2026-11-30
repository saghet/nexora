"""NEXORA OPPORTUNITIES — Official Colombia Compra Eficiente connectors (p6dx-8zbt, 9sue-ezhx, DIVIPOLA)."""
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

PROCESSES_SELECT = ",".join([
    "id_del_proceso",
    "referencia_del_proceso",
    "entidad",
    "nit_entidad",
    "departamento_entidad",
    "ciudad_entidad",
    "nombre_del_procedimiento",
    "descripci_n_del_procedimiento",
    "fase",
    "estado_del_procedimiento",
    "estado_de_apertura_del_proceso",
    "estado_resumen",
    "modalidad_de_contratacion",
    "tipo_de_contrato",
    "codigo_principal_de_categoria",
    "precio_base",
    "fecha_de_publicacion_del",
    "urlproceso",
])

PAA_SELECT = ",".join([
    "id",
    "identificador_unico",
    "descripcion",
    "fecha_esperada_de_inicio",
    "duracion_esperada",
    "unidad_de_duracion_esperada",
    "valor_total_esperado",
    "modalidad",
    "categorias_unspsc",
    "nombre_entidad",
    "nit_entidad",
    "annio",
    "fecha_de_carga_del_paa",
    "url_proceso",
])

_DEPT_CACHE: Optional[List[Dict[str, str]]] = None


class SecopOpportunitiesConnector:
    def __init__(self, socrata: Optional[SocrataClient] = None) -> None:
        self.socrata = socrata or SocrataClient()

    async def get_departments(self) -> List[Dict[str, str]]:
        global _DEPT_CACHE
        if _DEPT_CACHE is not None:
            return _DEPT_CACHE
        rows = await self.socrata.query(
            dataset_id=COLOMBIA_DATASETS["dane_divipola_dept"].dataset_id,
            order="nombre_departamento ASC",
            limit=50,
        )
        _DEPT_CACHE = [
            {
                "code": str(r.get("codigo_departamento") or ""),
                "name": str(r.get("nombre_departamento") or "").strip(),
            }
            for r in rows
            if r.get("nombre_departamento")
        ]
        return _DEPT_CACHE

    async def search_open_processes(
        self,
        keyword: Optional[str] = None,
        department: Optional[str] = None,
        municipality: Optional[str] = None,
        modality: Optional[str] = None,
        unspsc_prefix: Optional[str] = None,
        min_price_cop: Optional[Decimal] = None,
        max_price_cop: Optional[Decimal] = None,
        open_only: bool = True,
        limit: int = 80,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["secop2_processes"].dataset_id

        clauses: List[str] = []
        if open_only:
            clauses.append("estado_de_apertura_del_proceso='Abierto'")
        if department:
            safe_d = sanitize_soql_literal(department)
            clauses.append(f"upper(departamento_entidad) like '%{safe_d.upper()}%'")
        if municipality:
            safe_m = sanitize_soql_literal(municipality)
            clauses.append(f"upper(ciudad_entidad) like '%{safe_m.upper()}%'")
        if modality:
            safe_mod = sanitize_soql_literal(modality)
            clauses.append(f"modalidad_de_contratacion='{safe_mod}'")
        if unspsc_prefix:
            safe_u = sanitize_soql_literal(unspsc_prefix)
            clauses.append(f"starts_with(codigo_principal_de_categoria, '{safe_u}')")
        if min_price_cop is not None:
            clauses.append(f"precio_base >= {min_price_cop}")
        if max_price_cop is not None:
            clauses.append(f"precio_base <= {max_price_cop}")

        where = " AND ".join(clauses) if clauses else None
        q = sanitize_soql_literal(keyword) if keyword and keyword.strip() else None

        rows = await self.socrata.query(
            dataset_id=ds_id,
            select=PROCESSES_SELECT,
            where=where,
            q=q,
            order="fecha_de_publicacion_del DESC",
            limit=min(max(limit, 1), 200),
        )

        items: List[Dict[str, Any]] = []
        for r in rows:
            price = parse_cop_amount(r.get("precio_base"))
            items.append(
                {
                    "process_id": str(r.get("id_del_proceso") or r.get("referencia_del_proceso") or ""),
                    "reference": r.get("referencia_del_proceso"),
                    "entity_name": (r.get("entidad") or "Sin nombre").strip(),
                    "entity_nit": normalize_document_number(r.get("nit_entidad")),
                    "department": r.get("departamento_entidad"),
                    "municipality": r.get("ciudad_entidad"),
                    "title": r.get("nombre_del_procedimiento") or "Proceso sin título",
                    "description": r.get("descripci_n_del_procedimiento") or "",
                    "phase": r.get("fase"),
                    "status": r.get("estado_del_procedimiento") or r.get("estado_resumen"),
                    "open_status": r.get("estado_de_apertura_del_proceso"),
                    "modality": r.get("modalidad_de_contratacion"),
                    "contract_type": r.get("tipo_de_contrato"),
                    "unspsc_code": r.get("codigo_principal_de_categoria"),
                    "base_price_cop": price,
                    "is_lte_200m_cop": price <= THRESHOLD_200M_COP,
                    "published_at": str(r.get("fecha_de_publicacion_del") or "")[:10] or None,
                    "source_url": extract_socrata_url(r.get("urlproceso")),
                }
            )

        meta = {
            "dataset_id": ds_id,
            "name": COLOMBIA_DATASETS["secop2_processes"].name,
            "fetched_at": fetched_at,
            "records_fetched": len(items),
        }
        return items, meta

    async def search_paa(
        self,
        keyword: Optional[str] = None,
        year: Optional[int] = None,
        entity_nit: Optional[str] = None,
        modality: Optional[str] = None,
        min_value_cop: Optional[Decimal] = None,
        max_value_cop: Optional[Decimal] = None,
        limit: int = 80,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        fetched_at = datetime.now(timezone.utc).isoformat()
        ds_id = COLOMBIA_DATASETS["secop2_paa"].dataset_id

        clauses: List[str] = []
        if year is not None:
            clauses.append(f"annio='{int(year)}'")
        if entity_nit:
            clean_nit = sanitize_soql_literal(normalize_document_number(entity_nit, strip_nit_dv=True))
            if clean_nit:
                clauses.append(f"nit_entidad='{clean_nit}'")
        if modality:
            safe_mod = sanitize_soql_literal(modality)
            clauses.append(f"modalidad='{safe_mod}'")
        if min_value_cop is not None:
            clauses.append(f"valor_total_esperado >= {min_value_cop}")
        if max_value_cop is not None:
            clauses.append(f"valor_total_esperado <= {max_value_cop}")

        where = " AND ".join(clauses) if clauses else None
        q = sanitize_soql_literal(keyword) if keyword and keyword.strip() else None

        rows = await self.socrata.query(
            dataset_id=ds_id,
            select=PAA_SELECT,
            where=where,
            q=q,
            order="fecha_de_carga_del_paa DESC",
            limit=min(max(limit, 1), 200),
        )

        items: List[Dict[str, Any]] = []
        for r in rows:
            val = parse_cop_amount(r.get("valor_total_esperado"))
            items.append(
                {
                    "paa_id": str(r.get("id") or r.get("identificador_unico") or ""),
                    "fiscal_year": r.get("annio"),
                    "entity_name": (r.get("nombre_entidad") or "Sin nombre").strip(),
                    "entity_nit": normalize_document_number(r.get("nit_entidad")),
                    "description": r.get("descripcion") or "Sin descripción",
                    "modality": r.get("modalidad"),
                    "unspsc_codes": r.get("categorias_unspsc"),
                    "expected_value_cop": val,
                    "is_lte_200m_cop": val <= THRESHOLD_200M_COP,
                    "expected_start_date": str(r.get("fecha_esperada_de_inicio") or "")[:10] or None,
                    "duration": f"{r.get('duracion_esperada') or ''} {r.get('unidad_de_duracion_esperada') or ''}".strip() or None,
                    "source_url": extract_socrata_url(r.get("url_proceso")),
                }
            )

        meta = {
            "dataset_id": ds_id,
            "name": COLOMBIA_DATASETS["secop2_paa"].name,
            "fetched_at": fetched_at,
            "records_fetched": len(items),
        }
        return items, meta
