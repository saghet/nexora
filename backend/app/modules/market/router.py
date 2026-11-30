"""NEXORA MARKET INTELLIGENCE API Router (Discovery, Explorer, ETL Sync, Category Override, Export)."""
from decimal import Decimal
from typing import Literal, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.colombia.secop_contracts import THRESHOLD_200M_COP
from app.core.database import get_db
from app.models.procurement import Contract, EtlSyncRun
from app.modules.market.service import (
    compute_market_analytics,
    compute_opportunity_niches,
    export_niches_to_csv,
    export_niches_to_xlsx,
    load_market_universe,
)
from app.workers.etl_market import sync_secop2_market_contracts

router = APIRouter(prefix="/market", tags=["NEXORA MARKET INTELLIGENCE"])


class EtlSyncRequest(BaseModel):
    year: int = Field(default=2026, ge=2018, le=2030)
    max_value_cop: Decimal = Field(default=THRESHOLD_200M_COP, ge=1000000)
    department: Optional[str] = Field(default=None, max_length=80)
    max_records: int = Field(default=600, ge=50, le=5000)
    sync_mode: Literal["INCREMENTAL", "HISTORICAL"] = "INCREMENTAL"


class CategoryOverrideRequest(BaseModel):
    market_category_override: str = Field(..., min_length=3, max_length=120)
    recurrent_need_cluster: Optional[str] = Field(default=None, max_length=140)


@router.get("/discovery")
async def market_discovery(
    year: int = Query(default=2026, ge=2018, le=2030),
    max_value_cop: Decimal = Query(default=THRESHOLD_200M_COP, ge=1000000),
    department: Optional[str] = Query(default=None, max_length=80),
    municipality: Optional[str] = Query(default=None, max_length=80),
    category: Optional[str] = Query(default=None, max_length=120),
    w_demand: float = Query(default=0.20, ge=0, le=1),
    w_growth: float = Query(default=0.15, ge=0, le=1),
    w_recurrence: float = Query(default=0.15, ge=0, le=1),
    w_buyer_diversity: float = Query(default=0.15, ge=0, le=1),
    w_supplier_concentration: float = Query(default=0.10, ge=0, le=1),
    w_geo_coverage: float = Query(default=0.10, ge=0, le=1),
    w_economic_value: float = Query(default=0.15, ge=0, le=1),
    db: AsyncSession = Depends(get_db),
):
    """NEXORA MARKET DISCOVERY — Discover commercial niches with transparent 7-dimension Opportunity Index."""
    records, meta = await load_market_universe(
        db=db,
        year=year,
        max_value_cop=max_value_cop,
        department=department,
        municipality=municipality,
        category=category,
    )
    weights = {
        "demand": w_demand,
        "growth": w_growth,
        "recurrence": w_recurrence,
        "buyer_diversity": w_buyer_diversity,
        "supplier_concentration": w_supplier_concentration,
        "geo_coverage": w_geo_coverage,
        "economic_value": w_economic_value,
    }
    discovery = compute_opportunity_niches(records, weights=weights, min_contracts_per_niche=2)
    analytics = compute_market_analytics(records)
    return {
        "meta": meta,
        "filters": {
            "year": year,
            "max_value_cop": str(max_value_cop),
            "department": department or "TODOS",
            "municipality": municipality or "TODOS",
            "category": category or "TODAS",
        },
        "analytics": analytics,
        "discovery": discovery,
    }


@router.get("/explorer")
async def market_explorer(
    year: int = Query(default=2026, ge=2018, le=2030),
    max_value_cop: Decimal = Query(default=THRESHOLD_200M_COP, ge=0),
    min_value_cop: Optional[Decimal] = Query(default=None, ge=0),
    department: Optional[str] = Query(default=None, max_length=80),
    municipality: Optional[str] = Query(default=None, max_length=80),
    category: Optional[str] = Query(default=None, max_length=120),
    modality: Optional[str] = Query(default=None, max_length=120),
    keyword: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=80, ge=1, le=300),
    db: AsyncSession = Depends(get_db),
):
    """NEXORA MARKET EXPLORER — Explore contracts <= configurable threshold with full drill-down."""
    records, meta = await load_market_universe(
        db=db,
        year=year,
        max_value_cop=max_value_cop,
        min_value_cop=min_value_cop,
        department=department,
        municipality=municipality,
        category=category,
        modality=modality,
        keyword=keyword,
    )
    analytics = compute_market_analytics(records)
    return {
        "meta": meta,
        "total_matched": len(records),
        "analytics": analytics,
        "contracts": [
            {**r, "contract_value_cop": str(r["contract_value_cop"])}
            for r in records[:limit]
        ],
    }


@router.get("/export")
async def export_market_niches(
    year: int = Query(default=2026, ge=2018, le=2030),
    max_value_cop: Decimal = Query(default=THRESHOLD_200M_COP, ge=1000000),
    department: Optional[str] = Query(default=None, max_length=80),
    format: Literal["xlsx", "csv"] = Query(default="xlsx"),
    db: AsyncSession = Depends(get_db),
):
    records, _ = await load_market_universe(db=db, year=year, max_value_cop=max_value_cop, department=department)
    discovery = compute_opportunity_niches(records, min_contracts_per_niche=2)
    if format == "csv":
        return Response(
            content=export_niches_to_csv(discovery),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="nexora_nichos_{year}.csv"'},
        )
    return Response(
        content=export_niches_to_xlsx(discovery),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="nexora_nichos_{year}.xlsx"'},
    )


@router.post("/sync")
async def trigger_market_etl_sync(payload: EtlSyncRequest, db: AsyncSession = Depends(get_db)):
    """Trigger real incremental/historical SECOP II market ingestion into database."""
    return await sync_secop2_market_contracts(
        db=db,
        year=payload.year,
        max_value_cop=payload.max_value_cop,
        department=payload.department,
        max_records=payload.max_records,
        sync_mode=payload.sync_mode,
    )


@router.get("/sync-runs")
async def list_sync_runs(db: AsyncSession = Depends(get_db)):
    try:
        rows = (await db.execute(select(EtlSyncRun).order_by(desc(EtlSyncRun.started_at)).limit(20))).scalars().all()
        return {
            "runs": [
                {
                    "id": str(r.id),
                    "source_dataset": r.source_dataset,
                    "sync_mode": r.sync_mode,
                    "max_value_cop": str(r.max_value_cop),
                    "status": r.status,
                    "records_fetched": r.records_fetched,
                    "records_inserted": r.records_inserted,
                    "records_skipped_duplicates": r.records_skipped_duplicates,
                    "started_at": r.started_at.isoformat(),
                    "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                    "error_message": r.error_message,
                }
                for r in rows
            ]
        }
    except Exception:
        return {"runs": []}


@router.patch("/contracts/{contract_uuid}/category")
async def override_contract_category(
    contract_uuid: uuid.UUID,
    payload: CategoryOverrideRequest,
    db: AsyncSession = Depends(get_db),
):
    """Allow correcting a contract's market category while preserving original description & AI/UNSPSC label."""
    c = (await db.execute(select(Contract).where(Contract.id == contract_uuid))).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Contrato no encontrado en la base local.")
    c.market_category_override = payload.market_category_override.strip()
    if payload.recurrent_need_cluster:
        c.recurrent_need_cluster = payload.recurrent_need_cluster.strip()
    c.classification_method = "USER_OVERRIDE"
    await db.commit()
    return {
        "id": str(c.id),
        "original_description": c.object_description,
        "original_market_category": c.market_category,
        "market_category_override": c.market_category_override,
        "recurrent_need_cluster": c.recurrent_need_cluster,
    }
