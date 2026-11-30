"""NEXORA OPPORTUNITIES API Router."""
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Query

from app.connectors.colombia.secop_opportunities import SecopOpportunitiesConnector
from app.modules.opportunities.service import get_open_processes_opportunities, get_paa_opportunities

router = APIRouter(prefix="/opportunities", tags=["NEXORA OPPORTUNITIES"])


@router.get("/departments")
async def list_departments():
    """Official DANE DIVIPOLA departments catalog (vcjz-niiq)."""
    conn = SecopOpportunitiesConnector()
    depts = await conn.get_departments()
    return {"country": "CO", "source_dataset": "vcjz-niiq", "departments": depts}


@router.get("/processes")
async def search_processes(
    keyword: Optional[str] = Query(default=None, max_length=120),
    department: Optional[str] = Query(default=None, max_length=80),
    municipality: Optional[str] = Query(default=None, max_length=80),
    modality: Optional[str] = Query(default=None, max_length=120),
    unspsc_prefix: Optional[str] = Query(default=None, max_length=20),
    min_price_cop: Optional[Decimal] = Query(default=None, ge=0),
    max_price_cop: Optional[Decimal] = Query(default=None, ge=0),
    lte_200m_only: bool = Query(default=False),
    open_only: bool = Query(default=True),
    limit: int = Query(default=60, ge=1, le=200),
):
    return await get_open_processes_opportunities(
        keyword=keyword,
        department=department,
        municipality=municipality,
        modality=modality,
        unspsc_prefix=unspsc_prefix,
        min_price_cop=min_price_cop,
        max_price_cop=max_price_cop,
        lte_200m_only=lte_200m_only,
        open_only=open_only,
        limit=limit,
    )


@router.get("/paa")
async def search_paa(
    keyword: Optional[str] = Query(default=None, max_length=120),
    year: Optional[int] = Query(default=None, ge=2018, le=2030),
    entity_nit: Optional[str] = Query(default=None, max_length=30),
    modality: Optional[str] = Query(default=None, max_length=120),
    min_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    max_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    lte_200m_only: bool = Query(default=False),
    limit: int = Query(default=60, ge=1, le=200),
):
    return await get_paa_opportunities(
        keyword=keyword,
        year=year,
        entity_nit=entity_nit,
        modality=modality,
        min_value_cop=min_value_cop,
        max_value_cop=max_value_cop,
        lte_200m_only=lte_200m_only,
        limit=limit,
    )
