"""Verified Socrata SODA API client for Datos Abiertos Colombia (datos.gov.co)."""
import asyncio
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import ssl

import certifi
import httpx

from app.connectors.base import SourceConnector
from app.core.config import get_settings


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    dataset_id: str
    entity: str
    name: str
    update_frequency: str
    module: str


# All dataset IDs empirically verified HTTP 200 in Phase 1 (2026-11-26)
COLOMBIA_DATASETS: Dict[str, DatasetSpec] = {
    "secop2_contracts": DatasetSpec(
        "secop2_contracts", "jbjy-vk9h", "Colombia Compra Eficiente",
        "SECOP II - Contratos Electrónicos", "Diaria", "NEXORA CONTRACTS"
    ),
    "secop_integrated": DatasetSpec(
        "secop_integrated", "rpmr-utcd", "Colombia Compra Eficiente",
        "SECOP Integrado (I y II)", "Diaria", "NEXORA CONTRACTS"
    ),
    "secop2_processes": DatasetSpec(
        "secop2_processes", "p6dx-8zbt", "Colombia Compra Eficiente",
        "SECOP II - Procesos de Contratación", "Diaria", "NEXORA OPPORTUNITIES"
    ),
    "secop2_paa": DatasetSpec(
        "secop2_paa", "9sue-ezhx", "Colombia Compra Eficiente",
        "SECOP II - Plan Anual de Adquisiciones Detalle", "Diaria", "NEXORA OPPORTUNITIES"
    ),
    "secop2_additions": DatasetSpec(
        "secop2_additions", "cb9c-h8sn", "Colombia Compra Eficiente",
        "SECOP II - Adiciones", "Diaria", "NEXORA CONTRACTS"
    ),
    "secop2_suppliers": DatasetSpec(
        "secop2_suppliers", "qmzu-gj57", "Colombia Compra Eficiente",
        "SECOP II - Proveedores Registrados", "Diaria", "NEXORA BUSINESS"
    ),
    "secop2_fines": DatasetSpec(
        "secop2_fines", "it5q-hg94", "Colombia Compra Eficiente",
        "SECOP II - Multas y Sanciones", "Diaria", "NEXORA VERIFY"
    ),
    "secop1_processes": DatasetSpec(
        "secop1_processes", "f789-7hwg", "Colombia Compra Eficiente",
        "SECOP I - Procesos de Compra Pública", "Diaria", "NEXORA CONTRACTS"
    ),
    "tvec_consolidated": DatasetSpec(
        "tvec_consolidated", "rgxm-mmea", "Colombia Compra Eficiente",
        "Tienda Virtual del Estado Colombiano - Consolidado", "Mensual", "NEXORA CONTRACTS"
    ),
    "rues_open": DatasetSpec(
        "rues_open", "c82u-588k", "Confecámaras",
        "RUES - Personas Naturales, Jurídicas y ESAL", "Mensual", "NEXORA BUSINESS"
    ),
    "rues_establishments": DatasetSpec(
        "rues_establishments", "nb3d-v3n7", "Confecámaras",
        "RUES - Establecimientos, Agencias y Sucursales", "Mensual", "NEXORA BUSINESS"
    ),
    "supersociedades_top10k": DatasetSpec(
        "supersociedades_top10k", "6cat-2gcs", "Superintendencia de Sociedades",
        "10.000 Empresas más Grandes del País", "Anual", "NEXORA BUSINESS"
    ),
    "dafp_entities": DatasetSpec(
        "dafp_entities", "h7zv-k39x", "Función Pública (DAFP)",
        "Universo de Entidades", "Mensual", "NEXORA ENTITY"
    ),
    "dafp_pep": DatasetSpec(
        "dafp_pep", "3qxn-uc22", "Función Pública (DAFP)",
        "Personas Expuestas Políticamente (PEP)", "Frecuente", "NEXORA PUBLIC PROFILE"
    ),
    "pgn_siri_open": DatasetSpec(
        "pgn_siri_open", "iaeu-rcn6", "Procuraduría General de la Nación",
        "Antecedentes de SIRI (Datos Abiertos - Solo Coincidencia)", "Diaria", "NEXORA VERIFY"
    ),
    "dane_divipola_dept": DatasetSpec(
        "dane_divipola_dept", "vcjz-niiq", "DANE",
        "DIVIPOLA - Códigos Departamentos", "Catálogo", "CATALOG"
    ),
    "dane_divipola_muni": DatasetSpec(
        "dane_divipola_muni", "gdxc-w37w", "DANE",
        "DIVIPOLA - Códigos Municipios", "Catálogo", "CATALOG"
    ),
}


class SocrataClient(SourceConnector):
    """Async SODA API v2.1 client with retries, X-App-Token support, and certifi TLS."""

    country_code = "CO"
    source_name = "Datos Abiertos Colombia (SODA API)"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.socrata_base_url.rstrip("/")
        self._ssl_ctx = ssl.create_default_context(cafile=certifi.where())

    def _headers(self) -> Dict[str, str]:
        headers = {
            "User-Agent": "NEXORA-BI-Platform/1.0",
            "Accept": "application/json",
        }
        if self.settings.socrata_app_token:
            headers["X-App-Token"] = self.settings.socrata_app_token
        return headers

    async def query(
        self,
        dataset_id: str,
        where: Optional[str] = None,
        select: Optional[str] = None,
        group: Optional[str] = None,
        order: Optional[str] = None,
        q: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        max_retries: int = 2,
    ) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/resource/{dataset_id}.json"
        params: Dict[str, Any] = {"$limit": min(max(limit, 1), 50000), "$offset": max(offset, 0)}
        if where:
            params["$where"] = where
        if select:
            params["$select"] = select
        if group:
            params["$group"] = group
        if order:
            params["$order"] = order
        if q:
            params["$q"] = q

        last_err: Optional[Exception] = None
        async with httpx.AsyncClient(
            timeout=self.settings.socrata_timeout_seconds,
            verify=self._ssl_ctx,
            headers=self._headers(),
        ) as client:
            for attempt in range(max_retries + 1):
                try:
                    resp = await client.get(url, params=params)
                    if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    return data if isinstance(data, list) else []
                except Exception as exc:
                    last_err = exc
                    if attempt < max_retries:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    raise
        if last_err:
            raise last_err
        return []

    async def health_check(self) -> Dict[str, Any]:
        """Verify live connectivity against DIVIPOLA departments (33 rows, fast)."""
        rows = await self.query(
            dataset_id=COLOMBIA_DATASETS["dane_divipola_dept"].dataset_id,
            limit=1,
        )
        return {
            "source": self.source_name,
            "country": self.country_code,
            "status": "UP" if rows else "DEGRADED",
            "verified_datasets_count": len(COLOMBIA_DATASETS),
        }
