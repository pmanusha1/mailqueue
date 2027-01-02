from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from uuid import UUID

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    decode_access_token,
    hash_refresh_token,
    verify_password,
)
from app.modules.auth.model import RefreshSession, User
from app.modules.auth.repository import RefreshSessionRepository

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"

VALID_USER = {
    "name": "Manusha",
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
}

VALID_CREDENTIALS = {
    "email": VALID_USER["email"],
    "password": VALID_USER["password"],
}

TRUSTED_HEADERS = {
    "Origin": settings.frontend_url,
}


# ============================================================
# Fixtures and Helpers
# ============================================================


@pytest.fixture
async def registered_user(client: AsyncClient) -> dict:
    response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    return response.json()


async def count_sessions(db_session: AsyncSession) -> int:
    statement = select(func.count()).select_from(RefreshSession)
    result = await db_session.execute(statement)

    return result.scalar_one()


# ============================================================
# Successful Login Tests
# ============================================================


async def test_login_success(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0

    assert data["expires_in"] <= (settings.access_token_expire_minutes * 60)

    user_id = decode_access_token(data["access_token"])

    assert user_id == UUID(registered_user["id"])


async def test_login_response_schema(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    assert set(response.json()) == {
        "access_token",
        "token_type",
        "expires_in",
    }


async def test_login_response_cache_control(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


async def test_login_normalizes_email(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"].upper(),
            "password": VALID_USER["password"],
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200


async def test_login_returns_request_id(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4


# ============================================================
# Invalid Credentials Tests
# ============================================================


async def test_login_wrong_password(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"],
            "password": "IncorrectPassword@2026",
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401

    error = response.json()["error"]

    assert error["code"] == "INVALID_CREDENTIALS"
    assert error["message"] == "Invalid email or password."

    assert settings.refresh_cookie_name not in response.cookies


async def test_login_nonexistent_user(
    client: AsyncClient,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json={
            "email": "unknown@example.com",
            "password": VALID_USER["password"],
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401

    error = response.json()["error"]

    assert error["code"] == "INVALID_CREDENTIALS"
    assert error["message"] == "Invalid email or password."


async def test_login_inactive_user(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.is_active = False

    await db_session.commit()

    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401

    error = response.json()["error"]

    assert error["code"] == "INVALID_CREDENTIALS"
    assert error["message"] == "Invalid email or password."


async def test_login_does_not_reveal_user_existence(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    wrong_password_response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"],
            "password": "WrongPassword@2026",
        },
        headers=TRUSTED_HEADERS,
    )

    nonexistent_user_response = await client.post(
        LOGIN_URL,
        json={
            "email": "unknown@example.com",
            "password": "WrongPassword@2026",
        },
        headers=TRUSTED_HEADERS,
    )

    assert wrong_password_response.status_code == 401
    assert nonexistent_user_response.status_code == 401

    first_error = wrong_password_response.json()["error"]
    second_error = nonexistent_user_response.json()["error"]

    assert first_error["code"] == second_error["code"]
    assert first_error["message"] == second_error["message"]


async def test_failed_login_response_not_cached(
    client: AsyncClient,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"


# ============================================================
# Request Validation Tests
# ============================================================


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": VALID_USER["email"]},
        {"password": VALID_USER["password"]},
        {
            "email": "invalid-email",
            "password": VALID_USER["password"],
        },
        {
            "email": VALID_USER["email"],
            "password": "",
        },
        {
            "email": VALID_USER["email"],
            "password": "a" * 129,
        },
        {
            "email": VALID_USER["email"],
            "password": VALID_USER["password"],
            "is_admin": True,
        },
    ],
)
async def test_login_invalid_request(
    client: AsyncClient,
    payload: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=payload,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_login_validation_does_not_expose_password(
    client: AsyncClient,
) -> None:
    password = "SensitivePassword@" + ("x" * 129)

    response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"],
            "password": password,
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 422
    assert password not in response.text


# ============================================================
# Trusted Origin Tests
# ============================================================


async def test_login_missing_origin(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == "UNTRUSTED_ORIGIN"


@pytest.mark.parametrize(
    "origin",
    [
        "https://malicious.example.com",
        "null",
        "http://localhost:3000",
        "http://localhost:5173.evil.example.com",
    ],
)
async def test_login_untrusted_origin(
    client: AsyncClient,
    registered_user: dict,
    origin: str,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers={"Origin": origin},
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == "UNTRUSTED_ORIGIN"

    assert settings.refresh_cookie_name not in response.cookies


# ============================================================
# Refresh Cookie Security Tests
# ============================================================


async def test_login_sets_refresh_cookie(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    refresh_token = response.cookies.get(settings.refresh_cookie_name)

    assert refresh_token is not None
    assert len(refresh_token) >= 43
    assert refresh_token not in response.text


async def test_login_refresh_cookie_security_attributes(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    cookies = SimpleCookie()

    for header in response.headers.get_list("set-cookie"):
        cookies.load(header)

    assert settings.refresh_cookie_name in cookies

    refresh_cookie = cookies[settings.refresh_cookie_name]

    assert refresh_cookie["httponly"]
    assert refresh_cookie["path"] == settings.refresh_cookie_path

    assert refresh_cookie["samesite"].lower() == settings.cookie_samesite

    assert bool(refresh_cookie["secure"]) == settings.cookie_secure

    # Cookie should be host-only.
    assert not refresh_cookie["domain"]


async def test_login_refresh_cookie_max_age(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    cookies = SimpleCookie()

    for header in response.headers.get_list("set-cookie"):
        cookies.load(header)

    refresh_cookie = cookies[settings.refresh_cookie_name]

    max_age = int(refresh_cookie["max-age"])

    expected_max_age = settings.refresh_token_expire_days * 24 * 60 * 60

    assert 0 < max_age <= expected_max_age

    # Allow a small execution-time difference.
    assert max_age >= expected_max_age - 10


async def test_login_access_and_refresh_tokens_are_different(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    access_token = response.json()["access_token"]

    refresh_token = response.cookies.get(settings.refresh_cookie_name)

    assert refresh_token is not None
    assert access_token != refresh_token


# ============================================================
# Refresh Session Persistence Tests
# ============================================================


async def test_login_persists_refresh_session(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    statement = select(RefreshSession).where(
        RefreshSession.user_id == UUID(registered_user["id"])
    )

    result = await db_session.execute(statement)

    session = result.scalar_one()

    assert session.user_id == UUID(registered_user["id"])
    assert session.id == session.family_id
    assert session.parent_id is None
    assert session.consumed_at is None
    assert session.revoked_at is None


async def test_login_stores_hashed_refresh_token(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    refresh_token = response.cookies.get(settings.refresh_cookie_name)

    assert refresh_token is not None

    expected_hash = hash_refresh_token(refresh_token)

    statement = select(RefreshSession).where(RefreshSession.token_hash == expected_hash)

    result = await db_session.execute(statement)

    session = result.scalar_one()

    assert session.token_hash == expected_hash
    assert session.token_hash != refresh_token
    assert len(session.token_hash) == 64


async def test_login_session_absolute_expiration(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    before_login = datetime.now(UTC)

    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    after_login = datetime.now(UTC)

    assert response.status_code == 200

    result = await db_session.execute(select(RefreshSession))

    session = result.scalar_one()

    session_lifetime = timedelta(days=settings.refresh_token_expire_days)

    assert (
        before_login + session_lifetime
        <= session.expires_at
        <= after_login + session_lifetime
    )

    assert session.expires_at.utcoffset() is not None


async def test_multiple_logins_create_independent_families(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    first_response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    second_response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_token = first_response.cookies.get(settings.refresh_cookie_name)

    second_token = second_response.cookies.get(settings.refresh_cookie_name)

    assert first_token is not None
    assert second_token is not None
    assert first_token != second_token

    result = await db_session.execute(select(RefreshSession))

    sessions = result.scalars().all()

    assert len(sessions) == 2

    assert sessions[0].family_id != sessions[1].family_id

    for session in sessions:
        assert session.id == session.family_id
        assert session.parent_id is None
        assert session.consumed_at is None
        assert session.revoked_at is None


async def test_failed_login_does_not_create_session(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"],
            "password": "WrongPassword@2026",
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401

    assert await count_sessions(db_session) == 0


async def test_untrusted_origin_does_not_create_session(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers={"Origin": "https://evil.example.com"},
    )

    assert response.status_code == 403

    assert await count_sessions(db_session) == 0


async def test_inactive_user_does_not_create_session(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.is_active = False

    await db_session.commit()

    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 401

    assert await count_sessions(db_session) == 0


# ============================================================
# Password Hash Upgrade Tests
# ============================================================


async def test_login_upgrades_outdated_password_hash(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    from pwdlib.hashers.argon2 import Argon2Hasher

    old_hasher = Argon2Hasher(
        time_cost=1,
        memory_cost=8192,
        parallelism=1,
    )

    old_hash = old_hasher.hash(VALID_USER["password"])

    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.password_hash = old_hash

    await db_session.commit()

    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    await db_session.refresh(user)

    assert user.password_hash != old_hash

    assert verify_password(
        VALID_USER["password"],
        user.password_hash,
    )

    assert await count_sessions(db_session) == 1


async def test_login_does_not_rehash_current_password(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    original_hash = user.password_hash

    await db_session.commit()

    response = await client.post(
        LOGIN_URL,
        json=VALID_CREDENTIALS,
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    await db_session.refresh(user)

    assert user.password_hash == original_hash


# ============================================================
# Transaction Rollback Tests
# ============================================================


async def test_login_rolls_back_session_on_failure(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_create = RefreshSessionRepository.create

    async def failing_create(self, **kwargs):
        await original_create(self, **kwargs)

        raise RuntimeError("Simulated session creation failure")

    monkeypatch.setattr(
        RefreshSessionRepository,
        "create",
        failing_create,
    )

    # ASGITransport propagates unexpected application errors
    # with its default raise_app_exceptions=True setting.
    with pytest.raises(
        RuntimeError,
        match="Simulated session creation failure",
    ):
        await client.post(
            LOGIN_URL,
            json=VALID_CREDENTIALS,
            headers=TRUSTED_HEADERS,
        )

    assert await count_sessions(db_session) == 0


async def test_login_rolls_back_password_upgrade_on_failure(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pwdlib.hashers.argon2 import Argon2Hasher

    old_hasher = Argon2Hasher(
        time_cost=1,
        memory_cost=8192,
        parallelism=1,
    )

    old_hash = old_hasher.hash(VALID_USER["password"])

    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.password_hash = old_hash

    await db_session.commit()

    original_create = RefreshSessionRepository.create

    async def failing_create(self, **kwargs):
        await original_create(self, **kwargs)

        raise RuntimeError("Simulated session creation failure")

    monkeypatch.setattr(
        RefreshSessionRepository,
        "create",
        failing_create,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated session creation failure",
    ):
        await client.post(
            LOGIN_URL,
            json=VALID_CREDENTIALS,
            headers=TRUSTED_HEADERS,
        )

    await db_session.refresh(user)

    # Password upgrade must also be rolled back.
    assert user.password_hash == old_hash

    assert await count_sessions(db_session) == 0
