from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.modules.auth.model import RefreshSession, User


async def clean_database(session: AsyncSession) -> None:
    await session.execute(delete(RefreshSession))
    await session.execute(delete(User))
    await session.commit()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    database_url = settings.test_database_url

    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured.")

    url = make_url(database_url)

    if url.database != "mailqueue_test" or url.host not in {"127.0.0.1", "localhost"}:
        raise RuntimeError("Tests must use the local mailqueue_test database.")

    test_engine = create_async_engine(database_url)

    test_session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def override_get_db():
        async with test_session_factory() as session:
            yield session

    try:
        # Setup: Clean database before each test
        async with test_session_factory() as session:
            await clean_database(session)

        app.dependency_overrides[get_db] = override_get_db

        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)

        try:
            # Teardown: Clean database after each test
            async with test_session_factory() as session:
                await clean_database(session)
        finally:
            await test_engine.dispose()


@pytest.fixture
async def db_session(client) -> AsyncGenerator[AsyncSession, None]:
    test_engine = create_async_engine(settings.test_database_url)

    session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    try:
        async with session_factory() as session:
            yield session
    finally:
        await test_engine.dispose()
