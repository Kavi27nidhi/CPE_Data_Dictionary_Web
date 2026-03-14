import json
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from datetime import date  # BUG FIX 1: import date directly instead of using __import__("datetime").date(...)

from main import app
from database import get_db, Base
from models import CPEEntry

# ── Test DB setup ──────────────────────────────────────────────────────────────

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)

async def override_get_db():
    async with TestSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

# ── Fixtures ───────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as db:
        db.add_all([
            CPEEntry(
                cpe_title="Microsoft Windows 10",
                cpe_22_uri="cpe:/o:microsoft:windows_10",
                cpe_23_uri="cpe:2.3:o:microsoft:windows_10:*:*:*:*:*:*:*:*",
                reference_links=json.dumps(["https://microsoft.com/security"]),
                cpe_22_deprecation_date=None,
                cpe_23_deprecation_date=None,
            ),
            CPEEntry(
                cpe_title="Apache HTTP Server 2.4",
                cpe_22_uri="cpe:/a:apache:http_server:2.4",
                cpe_23_uri="cpe:2.3:a:apache:http_server:2.4:*:*:*:*:*:*:*",
                reference_links=json.dumps(["https://httpd.apache.org", "https://cve.mitre.org"]),
                cpe_22_deprecation_date=None,
                cpe_23_deprecation_date=None,
            ),
            CPEEntry(
                cpe_title="Old Deprecated Product",
                cpe_22_uri="cpe:/a:oldvendor:product:1.0",
                cpe_23_uri="cpe:2.3:a:oldvendor:product:1.0:*:*:*:*:*:*:*",
                reference_links=json.dumps([]),
                cpe_22_deprecation_date=date(2022, 6, 1),   # BUG FIX 1: clean date() usage
                cpe_23_deprecation_date=date(2023, 1, 15),
            ),
        ])
        await db.commit()

    yield

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

# ── Tests ──────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_all_cpes_default_pagination(client):
    r = await client.get("/api/cpes")
    assert r.status_code == 200
    data = r.json()
    assert data["page"] == 1
    assert data["limit"] == 10
    assert data["total"] == 3
    assert len(data["data"]) == 3

@pytest.mark.asyncio
async def test_pagination_limit(client):
    r1 = await client.get("/api/cpes?page=1&limit=2")
    assert r1.status_code == 200
    assert len(r1.json()["data"]) == 2
    assert r1.json()["total_pages"] == 2

    r2 = await client.get("/api/cpes?page=2&limit=2")
    assert r2.status_code == 200
    assert len(r2.json()["data"]) == 1

@pytest.mark.asyncio
async def test_search_by_title(client):
    r = await client.get("/api/cpes/search?cpe_title=apache")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert "Apache" in data["data"][0]["cpe_title"]

@pytest.mark.asyncio
async def test_search_by_cpe_22_uri(client):
    r = await client.get("/api/cpes/search?cpe_22_uri=microsoft")
    assert r.status_code == 200
    assert r.json()["total"] == 1

@pytest.mark.asyncio
async def test_search_by_deprecation_date(client):
    r = await client.get("/api/cpes/search?deprecation_date=2024-01-01")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert data["data"][0]["cpe_title"] == "Old Deprecated Product"

@pytest.mark.asyncio
async def test_search_no_results(client):
    r = await client.get("/api/cpes/search?cpe_title=nonexistentxyz")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 0
    assert data["data"] == []

@pytest.mark.asyncio
async def test_get_single_cpe(client):
    r = await client.get("/api/cpes/1")
    assert r.status_code == 200
    assert r.json()["id"] == 1

@pytest.mark.asyncio
async def test_get_cpe_not_found(client):
    r = await client.get("/api/cpes/9999")
    assert r.status_code == 404

@pytest.mark.asyncio
async def test_invalid_deprecation_date(client):
    r = await client.get("/api/cpes/search?deprecation_date=not-a-date")
    assert r.status_code == 400

@pytest.mark.asyncio
async def test_reference_links_are_list(client):
    r = await client.get("/api/cpes")
    for item in r.json()["data"]:
        assert isinstance(item["reference_links"], list)
