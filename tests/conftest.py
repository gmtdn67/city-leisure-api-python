import pytest
import pytest_asyncio

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from app.main import app
from app.core.config import settings
from app.core.database import get_db
from app.models import Base


if not settings.TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured")

if "city_leisure_test" not in settings.TEST_DATABASE_URL:
    raise RuntimeError("Tests must use city_leisure_test database")


test_engine = create_async_engine(
    settings.TEST_DATABASE_URL,
    echo=False,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepare_database():
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)

    yield

    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session():
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
def override_get_db(db_session):
    async def get_test_db():
        yield db_session

    app.dependency_overrides[get_db] = get_test_db

    yield

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(override_get_db):
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client