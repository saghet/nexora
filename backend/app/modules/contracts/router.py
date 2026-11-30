"""NEXORA CONTRACTS API Router."""
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.connectors.base import normalize_document_number
from app.connectors.colombia.secop_contracts import SecopContractsConnector, THRESHOLD_200M_COP
from app.modules.contracts.schemas import ContractAdditionOut, ContractSearchResponse
from app.modules.contracts.service import (
    execute_contracts_search,
    export_contracts_to_csv,
    export_contracts_to_xlsx,
)

router = APIRouter(prefix="/contracts", tags=["NEXORA CONTRACTS"])


@router.get("/search", response_model=ContractSearchResponse)
async def search_contracts(
    document: str = Query(..., min_length=4, max_length=30, description="Cédula o NIT a investigar"),
    lte_200m_only: bool = Query(default=False, description="Filtrar solo contratos <= $200.000.000 COP"),
    threshold_cop: Decimal = Query(default=THRESHOLD_200M_COP, ge=0, description="Umbral configurable en COP"),
    max_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    min_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    source_system: Optional[Literal["ALL", "SECOP_II", "SECOP_I"]] = Query(default="ALL"),
    year: Optional[int] = Query(default=None, ge=2000, le=2035),
    modality: Optional[str] = Query(default=None),
    contract_status: Optional[str] = Query(default=None, alias="status"),
    department: Optional[str] = Query(default=None),
    include_secop1: bool = Query(default=True),
    include_additions: bool = Query(default=True),
):
    doc_norm = normalize_document_number(document, strip_nit_dv=True)
    if len(doc_norm) < 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ingrese un número de cédula o NIT válido (mínimo 4 dígitos).",
        )

    return await execute_contracts_search(
        document=document,
        lte_200m_only=lte_200m_only,
        max_value_cop=max_value_cop,
        min_value_cop=min_value_cop,
        source_system=source_system,
        year=year,
        modality=modality,
        status=contract_status,
        department=department,
        include_secop1=include_secop1,
        include_additions=include_additions,
        threshold_cop=threshold_cop,
    )


@router.get("/{contract_id}/additions", response_model=list[ContractAdditionOut])
async def get_contract_additions(contract_id: str):
    """Fetch real SECOP II additions/modifications (cb9c-h8sn) for a specific contract."""
    connector = SecopContractsConnector()
    additions_map = await connector.fetch_additions_for_contracts([contract_id])
    return additions_map.get(contract_id, [])


@router.get("/export")
async def export_contracts(
    document: str = Query(..., min_length=4, max_length=30),
    format: Literal["csv", "xlsx"] = Query(default="xlsx"),
    lte_200m_only: bool = Query(default=False),
    threshold_cop: Decimal = Query(default=THRESHOLD_200M_COP, ge=0),
    max_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    min_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    source_system: Optional[Literal["ALL", "SECOP_II", "SECOP_I"]] = Query(default="ALL"),
    year: Optional[int] = Query(default=None, ge=2000, le=2035),
    modality: Optional[str] = Query(default=None),
    contract_status: Optional[str] = Query(default=None, alias="status"),
    department: Optional[str] = Query(default=None),
    include_secop1: bool = Query(default=True),
    include_additions: bool = Query(default=True),
):
    doc_norm = normalize_document_number(document, strip_nit_dv=True)
    if len(doc_norm) < 4:
        raise HTTPException(status_code=422, detail="Documento inválido para exportación.")

    data = await execute_contracts_search(
        document=document,
        lte_200m_only=lte_200m_only,
        max_value_cop=max_value_cop,
        min_value_cop=min_value_cop,
        source_system=source_system,
        year=year,
        modality=modality,
        status=contract_status,
        department=department,
        include_secop1=include_secop1,
        include_additions=include_additions,
        threshold_cop=threshold_cop,
    )

    if format == "csv":
        content = export_contracts_to_csv(data)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="nexora_contratos_{doc_norm}.csv"'},
        )

    content = export_contracts_to_xlsx(data)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="nexora_contratos_{doc_norm}.xlsx"'},
    )
