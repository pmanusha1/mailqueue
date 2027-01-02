from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
)
from app.modules.auth.model import User

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"

VALID_USER = {
    "name": "Manusha",
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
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


@pytest.fixture
async def access_token(
    client: AsyncClient,
    registered_user: dict,
) -> str:
    response = await client.post(
        LOGIN_URL,
        json={
            "email": VALID_USER["email"],
            "password": VALID_USER["password"],
        },
        headers=TRUSTED_HEADERS,
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def bearer_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def assert_authentication_error(
    response,
    expected_code: str = "INVALID_ACCESS_TOKEN",
) -> None:
    assert response.status_code == 401

    assert response.json()["error"]["code"] == expected_code

    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.headers["Cache-Control"] == "no-store"


# ============================================================
# Successful Authentication Tests
# ============================================================


async def test_get_current_user_success(
    client: AsyncClient,
    registered_user: dict,
    access_token: str,
) -> None:
    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == registered_user["id"]
    assert data["name"] == VALID_USER["name"]
    assert data["email"] == VALID_USER["email"]
    assert data["is_active"] is True
    assert data["created_at"] == registered_user["created_at"]


async def test_current_user_response_schema(
    client: AsyncClient,
    access_token: str,
) -> None:
    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert response.status_code == 200

    assert set(response.json()) == {
        "id",
        "name",
        "email",
        "is_active",
        "created_at",
    }


async def test_current_user_response_not_cached(
    client: AsyncClient,
    access_token: str,
) -> None:
    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


async def test_current_user_returns_request_id(
    client: AsyncClient,
    access_token: str,
) -> None:
    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert response.status_code == 200

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4


async def test_current_user_returns_latest_database_data(
    client: AsyncClient,
    registered_user: dict,
    access_token: str,
    db_session: AsyncSession,
) -> None:
    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.name = "Manusha Updated"

    await db_session.commit()

    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Manusha Updated"


# ============================================================
# Missing and Invalid Authorization Tests
# ============================================================


async def test_current_user_missing_authorization(
    client: AsyncClient,
) -> None:
    response = await client.get(ME_URL)

    assert_authentication_error(response)


@pytest.mark.parametrize(
    "authorization",
    [
        "",
        "Bearer",
        "Bearer ",
        "Basic dXNlcjpwYXNzd29yZA==",
        "Token invalid-token",
        "Bearer invalid-token",
        "Bearer abc.def.ghi",
    ],
)
async def test_current_user_invalid_authorization(
    client: AsyncClient,
    authorization: str,
) -> None:
    response = await client.get(
        ME_URL,
        headers={"Authorization": authorization},
    )

    assert_authentication_error(response)


async def test_current_user_rejects_refresh_token(
    client: AsyncClient,
) -> None:
    refresh_token = generate_refresh_token()

    response = await client.get(
        ME_URL,
        headers=bearer_headers(refresh_token),
    )

    assert_authentication_error(response)


async def test_current_user_cookie_is_not_access_token(
    client: AsyncClient,
    access_token: str,
) -> None:
    # The login fixture has already populated the cookie jar.
    assert client.cookies.get(settings.refresh_cookie_name) is not None

    # Send no Authorization header.
    response = await client.get(ME_URL)

    assert_authentication_error(response)


# ============================================================
# JWT Security Tests
# ============================================================


async def test_current_user_expired_token(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    now = datetime.now(UTC)

    payload = {
        "sub": registered_user["id"],
        "iat": now - timedelta(minutes=30),
        "exp": now - timedelta(minutes=15),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(uuid4()),
    }

    expired_token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    response = await client.get(
        ME_URL,
        headers=bearer_headers(expired_token),
    )

    assert_authentication_error(
        response,
        expected_code="ACCESS_TOKEN_EXPIRED",
    )


async def test_current_user_tampered_token(
    client: AsyncClient,
    access_token: str,
) -> None:
    header, payload, signature = access_token.split(".")

    replacement = "A" if signature[0] != "A" else "B"

    tampered_signature = replacement + signature[1:]

    tampered_token = f"{header}.{payload}.{tampered_signature}"

    response = await client.get(
        ME_URL,
        headers=bearer_headers(tampered_token),
    )

    assert_authentication_error(response)


async def test_current_user_wrong_signing_secret(
    client: AsyncClient,
    registered_user: dict,
) -> None:
    now = datetime.now(UTC)

    payload = {
        "sub": registered_user["id"],
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(uuid4()),
    }

    invalid_token = jwt.encode(
        payload,
        "incorrect-signing-secret-for-testing-only",
        algorithm=settings.jwt_algorithm,
    )

    response = await client.get(
        ME_URL,
        headers=bearer_headers(invalid_token),
    )

    assert_authentication_error(response)


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "untrusted-issuer"),
        ("aud", "different-api"),
        ("type", "refresh"),
        ("sub", "not-a-valid-uuid"),
    ],
)
async def test_current_user_invalid_jwt_claims(
    client: AsyncClient,
    registered_user: dict,
    claim: str,
    value: str,
) -> None:
    now = datetime.now(UTC)

    payload = {
        "sub": registered_user["id"],
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(uuid4()),
    }

    payload[claim] = value

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    response = await client.get(
        ME_URL,
        headers=bearer_headers(token),
    )

    assert_authentication_error(response)


# ============================================================
# User Account Validation Tests
# ============================================================


async def test_current_user_nonexistent_user(
    client: AsyncClient,
) -> None:
    token = create_access_token(
        user_id=uuid4(),
    )

    response = await client.get(
        ME_URL,
        headers=bearer_headers(token),
    )

    assert_authentication_error(response)


async def test_current_user_inactive_user(
    client: AsyncClient,
    registered_user: dict,
    access_token: str,
    db_session: AsyncSession,
) -> None:
    user = await db_session.get(
        User,
        UUID(registered_user["id"]),
    )

    assert user is not None

    user.is_active = False

    await db_session.commit()

    response = await client.get(
        ME_URL,
        headers=bearer_headers(access_token),
    )

    assert_authentication_error(response)


async def test_current_user_deleted_user(
    client: AsyncClient,
    registered_user: dict,
    db_session: AsyncSession,
) -> None:
    user_id = UUID(registered_user["id"])

    # Generate a valid token without creating a refresh session.
    token = create_access_token(user_id=user_id)

    user = await db_session.get(User, user_id)

    assert user is not None

    await db_session.delete(user)
    await db_session.commit()

    response = await client.get(
        ME_URL,
        headers=bearer_headers(token),
    )

    assert_authentication_error(response)


# ============================================================
# Error Response Tests
# ============================================================


async def test_current_user_error_request_id(
    client: AsyncClient,
) -> None:
    response = await client.get(ME_URL)

    assert_authentication_error(response)

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4

    assert response.json()["error"]["request_id"] == request_id


async def test_current_user_does_not_expose_invalid_token(
    client: AsyncClient,
) -> None:
    invalid_token = "sensitive-invalid-token-for-testing"

    response = await client.get(
        ME_URL,
        headers=bearer_headers(invalid_token),
    )

    assert_authentication_error(response)

    assert invalid_token not in response.text
