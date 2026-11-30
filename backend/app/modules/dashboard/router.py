"""NEXORA Executive Dashboard API Router."""
from typing import Optional

from fastapi import APIRouter, Query

from app.modules.dashboard.service import build_dashboard_overview

router = APIRouter(prefix="/dashboard", tags=["NEXORA DASHBOARD"])


@router.get("/overview")
async def dashboard_overview(
    year: int = Query(default=2026, ge=2018, le=2030),
    department: Optional[str] = Query(default=None, max_length=80),
    lte_200m_only: bool = Query(default=False),
):
    return await build_dashboard_overview(
        year=year,
        department=department,
        lte_200m_only=lte_200m_only,
    )
