"""Phase 9 verification tests: Multi-tenant isolation, SaaS plan quotas, API key RBAC, and live watchlist check."""
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app


@pytest_asyncio.fixture
async def saas_client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_multitenant_isolation_quotas_and_live_check(saas_client: AsyncClient):
    # Register Org A (FREE plan: max 3 watchlists, no API key access)
    r_a = await saas_client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Empresa Alfa SAS",
            "full_name": "Ana Alfa",
            "email": "ana@alfa.co",
            "password": "StrongPasswordA2026!",
        },
    )
    assert r_a.status_code == 201
    hdr_a = {"Authorization": f"Bearer {r_a.json()['access_token']}"}

    # Register Org B
    r_b = await saas_client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Empresa Beta SAS",
            "full_name": "Beto Beta",
            "email": "beto@beta.co",
            "password": "StrongPasswordB2026!",
        },
    )
    assert r_b.status_code == 201
    hdr_b = {"Authorization": f"Bearer {r_b.json()['access_token']}"}

    # Org A creates 3 watchlists (reaches FREE limit)
    w_ids = []
    for i, target in enumerate(["899999068", "800197268", "software"]):
        t_type = "KEYWORD" if target == "software" else "CONTRACTOR"
        rw = await saas_client.post(
            "/api/v1/monitor/watchlists",
            headers=hdr_a,
            json={"target_type": t_type, "target_identifier": target, "label": f"Watch {i+1}", "notify_email": True},
        )
        assert rw.status_code == 201
        w_ids.append(rw.json()["id"])

    # 4th watchlist must be rejected with 403 (FREE plan quota enforced)
    r_over = await saas_client.post(
        "/api/v1/monitor/watchlists",
        headers=hdr_a,
        json={"target_type": "KEYWORD", "target_identifier": "obras", "label": "Watch 4", "notify_email": True},
    )
    assert r_over.status_code == 403

    # Strict tenant isolation: Org B sees 0 watchlists and CANNOT delete or check Org A's watchlist
    r_b_list = await saas_client.get("/api/v1/monitor/watchlists", headers=hdr_b)
    assert r_b_list.status_code == 200
    assert r_b_list.json()["count"] == 0

    r_b_del = await saas_client.delete(f"/api/v1/monitor/watchlists/{w_ids[0]}", headers=hdr_b)
    assert r_b_del.status_code == 404

    # API keys blocked on FREE plan
    r_key = await saas_client.post("/api/v1/auth/api-keys", headers=hdr_a, json={"name": "Integración ERP"})
    assert r_key.status_code == 403

    # Audit logs visible for OWNER of Org A
    r_audit = await saas_client.get("/api/v1/auth/audit-logs", headers=hdr_a)
    assert r_audit.status_code == 200
    assert len(r_audit.json()["audit_logs"]) >= 4

    # Live check of Org A's KEYWORD watchlist against real SECOP II open processes
    r_chk = await saas_client.post(f"/api/v1/monitor/watchlists/{w_ids[2]}/check", headers=hdr_a)
    assert r_chk.status_code == 200
    assert r_chk.json()["watchlist_id"] == w_ids[2]
    assert "latest_records" in r_chk.json()
