from datetime import datetime, timezone
import hashlib
import re
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, decode_token, hash_password, verify_password
from app.models.corporate_verify import AuditLog
from app.models.saas import ApiKey, Organization, PLAN_DEFAULT_LIMITS, PlanTier, Subscription, User, UserRole
from app.modules.saas.schemas import LoginRequest, RegisterRequest, TokenResponse, UserProfileOut

router = APIRouter(prefix="/auth", tags=["Authentication & Multi-Tenant SaaS"])
bearer_scheme = HTTPBearer(auto_error=False)


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base[:80]}-{uuid.uuid4().hex[:6]}"


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Autenticación requerida")

    payload = decode_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido o expirado")

    try:
        user_id = uuid.UUID(payload["sub"])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token malformado") from exc

    stmt = (
        select(User)
        .options(selectinload(User.organization).selectinload(Organization.subscription))
        .where(User.id == user_id, User.is_active.is_(True))
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario inactivo o no encontrado")
    return user


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    existing = (await db.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El correo electrónico ya está registrado")

    org = Organization(
        name=payload.organization_name.strip(),
        slug=_slugify(payload.organization_name),
        tax_id=payload.tax_id.strip() if payload.tax_id else None,
        country_code="CO",
    )
    db.add(org)
    await db.flush()

    free_limits = PLAN_DEFAULT_LIMITS[PlanTier.FREE]
    sub = Subscription(
        organization_id=org.id,
        plan_tier=PlanTier.FREE,
        status="ACTIVE",
        monthly_query_limit=free_limits["monthly_queries"],
        max_users=free_limits["max_users"],
        max_watchlists=free_limits["max_watchlists"],
        api_access_enabled=free_limits["api_enabled"],
    )
    db.add(sub)

    user = User(
        organization_id=org.id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.OWNER,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()

    db.add(
        AuditLog(
            organization_id=org.id,
            user_id=user.id,
            action="AUTH_REGISTER",
            resource="users",
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:300],
            details_json={"plan": PlanTier.FREE.value},
        )
    )
    await db.commit()

    settings = get_settings()
    token = create_access_token(str(user.id), str(org.id), user.role.value)
    return TokenResponse(access_token=token, expires_in_minutes=settings.nexora_access_token_expire_minutes)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    stmt = select(User).where(User.email == payload.email.lower(), User.is_active.is_(True))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")

    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="AUTH_LOGIN",
            resource="sessions",
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:300],
        )
    )
    await db.commit()

    settings = get_settings()
    token = create_access_token(str(user.id), str(user.organization_id), user.role.value)
    return TokenResponse(access_token=token, expires_in_minutes=settings.nexora_access_token_expire_minutes)


@router.get("/me", response_model=UserProfileOut)
async def me(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    return UserProfileOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_active=current_user.is_active,
        last_login_at=current_user.last_login_at,
        organization=current_user.organization,
        subscription=current_user.organization.subscription,
    )


@router.get("/plans")
async def list_saas_plans():
    """Return commercial SaaS plans specification (billing gateway deferred until commercial validation)."""
    return {
        "billing_status": "ARCHITECTURE_READY_NO_LIVE_CHARGES",
        "plans": [
            {
                "tier": tier.value,
                **limits,
            }
            for tier, limits in PLAN_DEFAULT_LIMITS.items()
        ],
    }


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)


@router.get("/api-keys")
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(ApiKey)
        .where(ApiKey.organization_id == current_user.organization_id, ApiKey.is_active.is_(True))
        .order_by(ApiKey.created_at.desc())
    )
    keys = (await db.execute(stmt)).scalars().all()
    return {
        "api_keys": [
            {
                "id": str(k.id),
                "name": k.name,
                "key_prefix": k.key_prefix,
                "created_at": k.created_at.isoformat(),
                "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            }
            for k in keys
        ]
    }


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
async def create_api_key(
    payload: ApiKeyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in (UserRole.OWNER, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Solo OWNER o ADMIN puede gestionar API keys.")
    sub = current_user.organization.subscription
    if not sub or not sub.api_access_enabled:
        raise HTTPException(
            status_code=403,
            detail="El acceso API para terceros está disponible a partir del plan BUSINESS/ENTERPRISE.",
        )

    raw_secret = f"nxr_{secrets.token_urlsafe(32)}"
    prefix = raw_secret[:12]
    key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()

    key_row = ApiKey(
        organization_id=current_user.organization_id,
        name=payload.name.strip(),
        key_prefix=prefix,
        key_hash=key_hash,
    )
    db.add(key_row)
    db.add(
        AuditLog(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="API_KEY_CREATE",
            resource="api_keys",
            details_json={"prefix": prefix, "name": payload.name.strip()},
        )
    )
    await db.commit()
    return {
        "id": str(key_row.id),
        "name": key_row.name,
        "key_prefix": prefix,
        "secret_once": raw_secret,
        "warning": "Guarda esta llave ahora; no se volverá a mostrar.",
    }


@router.get("/audit-logs")
async def list_audit_logs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in (UserRole.OWNER, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Solo OWNER o ADMIN puede consultar la auditoría.")
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == current_user.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
    )
    logs = (await db.execute(stmt)).scalars().all()
    return {
        "audit_logs": [
            {
                "id": str(l.id),
                "action": l.action,
                "resource": l.resource,
                "ip_address": l.ip_address,
                "details": l.details_json,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }
