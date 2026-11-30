"""Phase 2 verification tests: normalizers, SoQL safety, multi-tenant auth, and live SODA API."""
from decimal import Decimal
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.connectors.base import (
    extract_socrata_url,
    normalize_document_number,
    parse_cop_amount,
    sanitize_soql_literal,
)
from app.connectors.colombia.socrata_client import COLOMBIA_DATASETS, SocrataClient
from app.core.database import Base, get_db
from app.main import app


@pytest_asyncio.fixture
async def test_client():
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


def test_document_normalization():
    assert normalize_document_number("7534386        ") == "7534386"
    assert normalize_document_number("899999068.00") == "899999068"
    assert normalize_document_number("900.123.456-7", strip_nit_dv=True) == "900123456"
    assert normalize_document_number("900.123.456-7", strip_nit_dv=False) == "9001234567"
    assert normalize_document_number(None) == ""


def test_cop_amount_and_soql_sanitization():
    assert parse_cop_amount("199500000") == Decimal("199500000.00")
    assert parse_cop_amount("$ 6,012,499,968.00") == Decimal("6012499968.00")
    assert parse_cop_amount("invalid") == Decimal("0.00")
    assert sanitize_soql_literal("899999068' OR 1=1;--") == "899999068'' OR 1=1--"
    assert extract_socrata_url({"url": "https://www.datos.gov.co/d/jbjy-vk9h"}) == "https://www.datos.gov.co/d/jbjy-vk9h"


@pytest.mark.asyncio
async def test_health_and_sources_catalog(test_client: AsyncClient):
    r_health = await test_client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.headers["x-content-type-options"] == "nosniff"
    assert r_health.headers["x-frame-options"] == "DENY"
    body = r_health.json()
    assert body["status"] == "ok"
    assert body["verified_sources_count"] == len(COLOMBIA_DATASETS)

    r_cat = await test_client.get("/api/v1/sources/catalog")
    assert r_cat.status_code == 200
    assert r_cat.json()["total_datasets"] == len(COLOMBIA_DATASETS)


@pytest.mark.asyncio
async def test_multitenant_auth_flow(test_client: AsyncClient):
    reg = await test_client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Consultora Andina S.A.S.",
            "tax_id": "900123456",
            "full_name": "Laura Gómez",
            "email": "laura@andina.co",
            "password": "NexoraStrongPassword2026!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert token

    # Duplicate email rejected
    dup = await test_client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Otra SAS",
            "full_name": "Laura Gómez",
            "email": "laura@andina.co",
            "password": "NexoraStrongPassword2026!",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login = await test_client.post(
        "/api/v1/auth/login",
        json={"email": "laura@andina.co", "password": "NexoraStrongPassword2026!"},
    )
    assert login.status_code == 200
    login_token = login.json()["access_token"]

    # /me returns organization + FREE subscription
    me = await test_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {login_token}"})
    assert me.status_code == 200
    profile = me.json()
    assert profile["email"] == "laura@andina.co"
    assert profile["organization"]["name"] == "Consultora Andina S.A.S."
    assert profile["subscription"]["plan_tier"] == "FREE"
    assert profile["subscription"]["monthly_query_limit"] == 50


@pytest.mark.asyncio
async def test_live_socrata_connector():
    """Live integration test against real Datos Abiertos Colombia SODA API."""
    client = SocrataClient()
    health = await client.health_check()
    assert health["status"] == "UP"

    rows = await client.query(
        dataset_id=COLOMBIA_DATASETS["secop2_contracts"].dataset_id,
        limit=1,
    )
    assert len(rows) == 1
    assert "id_contrato" in rows[0] or "nombre_entidad" in rows[0]
