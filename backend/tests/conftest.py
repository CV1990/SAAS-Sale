import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.main import app


# Use in-memory SQLite for tests (requires aiosqlite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create async test engine with SQLite in-memory database."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        # Import all models to register with Base
        import app.modules.auth.models  # noqa: F401
        import app.modules.crm.models  # noqa: F401
        import app.modules.erp.accounting.models  # noqa: F401
        import app.modules.erp.hr.models  # noqa: F401
        import app.modules.erp.purchase.models  # noqa: F401
        import app.modules.inventory.models  # noqa: F401
        import app.modules.sales.models  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create async session for each test with rollback after."""
    TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


@pytest_asyncio.fixture
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create async test client with overridden DB dependency."""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_tenant(test_db: AsyncSession):
    """Create a test tenant in DB."""
    from app.modules.auth.models import Tenant, PlanType
    tenant = Tenant(
        name="Test Company",
        slug="test-company",
        plan=PlanType.pro,
        max_users=50,
    )
    test_db.add(tenant)
    await test_db.flush()
    await test_db.refresh(tenant)
    return tenant


@pytest_asyncio.fixture
async def test_user(test_db: AsyncSession, test_tenant):
    """Create a test admin user in DB."""
    from app.modules.auth.models import User, UserRole
    user = User(
        tenant_id=test_tenant.id,
        email="admin@testcompany.com",
        hashed_password=get_password_hash("Test1234!"),
        full_name="Test Admin",
        role=UserRole.admin,
        is_superuser=False,
        is_active=True,
    )
    test_db.add(user)
    await test_db.flush()
    await test_db.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user) -> dict:
    """Return Authorization header dict with valid JWT for test_user."""
    token = create_access_token(
        data={"sub": str(test_user.id), "tenant_id": test_user.tenant_id}
    )
    return {"Authorization": f"Bearer {token}"}
