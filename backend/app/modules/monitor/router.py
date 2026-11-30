"""NEXORA MONITOR API Router — Strict multi-tenant isolation & live SECOP II checks."""
from datetime import datetime, timezone
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.base import normalize_document_number
from app.connectors.colombia.secop_contracts import SecopContractsConnector
from app.connectors.colombia.secop_opportunities import SecopOpportunitiesConnector
from app.core.database import get_db
from app.models.corporate_verify import AuditLog, Watchlist
from app.models.saas import User
from app.modules.entity.service import analyze_public_entity
from app.modules.monitor.notifications import get_notification_channels_status
from app.modules.saas.router import get_current_user

router = APIRouter(prefix="/monitor", tags=["NEXORA MONITOR"])


class WatchlistCreateRequest(BaseModel):
    target_type: Literal["CONTRACTOR", "ENTITY", "KEYWORD"]
    target_identifier: str = Field(..., min_length=3, max_length=160)
    label: str = Field(..., min_length=2, max_length=200)
    notify_email: bool = True


@router.get("/channels")
async def list_channels():
    return {"channels": get_notification_channels_status()}


@router.get("/watchlists")
async def list_watchlists(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Watchlist)
        .where(Watchlist.organization_id == current_user.organization_id, Watchlist.is_active.is_(True))
        .order_by(Watchlist.created_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    max_allowed = current_user.organization.subscription.max_watchlists if current_user.organization.subscription else 3
    return {
        "organization_id": str(current_user.organization_id),
        "count": len(rows),
        "max_watchlists": max_allowed,
        "watchlists": [
            {
                "id": str(w.id),
                "target_type": w.target_type,
                "target_identifier": w.target_identifier,
                "label": w.label,
                "notify_email": w.notify_email,
                "last_checked_at": w.last_checked_at.isoformat() if w.last_checked_at else None,
                "created_at": w.created_at.isoformat(),
            }
            for w in rows
        ],
    }


@router.post("/watchlists", status_code=status.HTTP_201_CREATED)
async def create_watchlist(
    payload: WatchlistCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = current_user.organization.subscription
    max_allowed = sub.max_watchlists if sub else 3

    count_stmt = select(func.count(Watchlist.id)).where(
        Watchlist.organization_id == current_user.organization_id,
        Watchlist.is_active.is_(True),
    )
    current_count = (await db.execute(count_stmt)).scalar() or 0
    if current_count >= max_allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Límite del plan alcanzado ({max_allowed} monitoreos activos). Actualiza tu plan SaaS.",
        )

    identifier = (
        normalize_document_number(payload.target_identifier, strip_nit_dv=True)
        if payload.target_type in ("CONTRACTOR", "ENTITY")
        else payload.target_identifier.strip()
    )
    if len(identifier) < 3:
        raise HTTPException(status_code=422, detail="Identificador de monitoreo inválido.")

    w = Watchlist(
        organization_id=current_user.organization_id,
        created_by_user_id=current_user.id,
        target_type=payload.target_type,
        target_identifier=identifier,
        label=payload.label.strip(),
        notify_email=payload.notify_email,
        notify_channels_config={"email": payload.notify_email, "telegram": False, "whatsapp": False},
    )
    db.add(w)
    await db.flush()
    db.add(
        AuditLog(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="WATCHLIST_CREATE",
            resource="watchlists",
            details_json={"watchlist_id": str(w.id), "target_type": w.target_type, "target": identifier},
        )
    )
    await db.commit()
    return {
        "id": str(w.id),
        "target_type": w.target_type,
        "target_identifier": w.target_identifier,
        "label": w.label,
        "notify_email": w.notify_email,
    }


@router.delete("/watchlists/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watchlist(
    watchlist_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Watchlist).where(
        Watchlist.id == watchlist_id,
        Watchlist.organization_id == current_user.organization_id,
    )
    w = (await db.execute(stmt)).scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Monitoreo no encontrado en tu organización.")
    await db.delete(w)
    await db.commit()


@router.post("/watchlists/{watchlist_id}/check")
async def check_watchlist_now(
    watchlist_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Execute a real live check against official Colombian datasets for this tenant's watchlist."""
    stmt = select(Watchlist).where(
        Watchlist.id == watchlist_id,
        Watchlist.organization_id == current_user.organization_id,
    )
    w = (await db.execute(stmt)).scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Monitoreo no encontrado en tu organización.")

    checked_at = datetime.now(timezone.utc)
    if w.target_type == "CONTRACTOR":
        conn = SecopContractsConnector()
        contracts, _ = await conn.search_by_document(w.target_identifier, include_secop1=False, include_additions=False, limit_per_source=10)
        findings = [
            {
                "id": c["contract_id"],
                "date": c.get("signed_at"),
                "entity": c.get("entity_name"),
                "value_cop": str(c.get("contract_value_cop")),
                "status": c.get("status"),
            }
            for c in contracts[:5]
        ]
    elif w.target_type == "ENTITY":
        an = await analyze_public_entity(w.target_identifier, limit_contracts=15)
        findings = [
            {
                "id": c["contract_id"],
                "date": c.get("signed_at"),
                "entity": c.get("contractor_name"),
                "value_cop": str(c.get("contract_value_cop")),
                "status": c.get("status"),
            }
            for c in an["recent_contracts"][:5]
        ]
    else:
        opp = SecopOpportunitiesConnector()
        items, _ = await opp.search_open_processes(keyword=w.target_identifier, open_only=True, limit=10)
        findings = [
            {
                "id": p["process_id"],
                "date": p.get("published_at"),
                "entity": p.get("entity_name"),
                "value_cop": str(p.get("base_price_cop")),
                "status": p.get("title"),
            }
            for p in items[:5]
        ]

    w.last_checked_at = checked_at
    await db.commit()
    return {
        "watchlist_id": str(w.id),
        "label": w.label,
        "target_type": w.target_type,
        "target_identifier": w.target_identifier,
        "checked_at_utc": checked_at.isoformat(),
        "matches_found": len(findings),
        "latest_records": findings,
    }
