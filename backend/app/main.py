"""NEXORA — Business Intelligence Platform FastAPI Entrypoint."""
from collections import defaultdict, deque
from datetime import datetime, timezone
import time
from typing import Any, Deque, Dict

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.core.config import get_settings
from app.modules.ai.router import router as ai_router
from app.modules.competitors.router import router as competitors_router
from app.modules.contracts.router import router as contracts_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.entity.router import router as entity_router
from app.modules.market.router import router as market_router
from app.modules.monitor.router import router as monitor_router
from app.modules.opportunities.router import router as opportunities_router
from app.modules.profile360.router import router as profile360_router
from app.modules.saas.router import router as auth_router

settings = get_settings()

app = FastAPI(
    title=settings.nexora_app_name,
    version="0.2.0",
    description="Plataforma de inteligencia empresarial, contratación pública y análisis de oportunidades en Colombia.",
    openapi_url=f"{settings.nexora_api_v1_prefix}/openapi.json",
    docs_url=f"{settings.nexora_api_v1_prefix}/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


_RATE_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)
RATE_LIMIT_MAX_REQUESTS = 120
RATE_LIMIT_WINDOW_SECONDS = 60.0


@app.middleware("http")
async def add_owasp_security_and_rate_limit(request: Request, call_next) -> Response:
    client_ip = request.client.host if request.client else "unknown"
    # Apply sliding-window rate limiting on non-test external traffic
    if client_ip not in ("testclient", "127.0.0.1", "localhost", "unknown"):
        now = time.monotonic()
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
            return JSONResponse(
                status_code=429,
                content={"detail": "Límite de solicitudes excedido. Intente nuevamente en 60 segundos."},
                headers={"Retry-After": "60"},
            )
        bucket.append(now)

    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-XSS-Protection"] = "0"
    return response


app.include_router(auth_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(contracts_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(profile360_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(opportunities_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(entity_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(competitors_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(ai_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(dashboard_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(market_router, prefix=settings.nexora_api_v1_prefix)
app.include_router(monitor_router, prefix=settings.nexora_api_v1_prefix)


@app.get(f"{settings.nexora_api_v1_prefix}/health", tags=["System"])
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "nexora-api",
        "version": "0.2.0",
        "environment": settings.nexora_env,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "country_default": "CO",
        "verified_sources_count": len(COLOMBIA_DATASETS),
    }


@app.get(f"{settings.nexora_api_v1_prefix}/sources/catalog", tags=["System"])
async def sources_catalog() -> Dict[str, Any]:
    """Return the verified official Colombian dataset registry (Phase 1 & 2)."""
    return {
        "country": "CO",
        "provider": "Datos Abiertos Colombia (SODA API)",
        "total_datasets": len(COLOMBIA_DATASETS),
        "datasets": [
            {
                "key": spec.key,
                "dataset_id": spec.dataset_id,
                "entity": spec.entity,
                "name": spec.name,
                "update_frequency": spec.update_frequency,
                "module": spec.module,
                "endpoint": f"{settings.socrata_base_url}/resource/{spec.dataset_id}.json",
            }
            for spec in COLOMBIA_DATASETS.values()
        ],
    }


@app.get(f"{settings.nexora_api_v1_prefix}/sources/live-check", tags=["System"])
async def sources_live_check() -> Dict[str, Any]:
    """Execute a real, lightweight live ping against Datos Abiertos Colombia."""
    client = SocrataClient()
    return await client.health_check()
