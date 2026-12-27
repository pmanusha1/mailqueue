import asyncio
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.modules.auth.model import User

REGISTER_URL = "/api/v1/auth/register"

VALID_USER = {
    "name": "Manusha",
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
}


async def test_database_readiness(client: AsyncClient):
    response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["database"] == "connected"


async def test_successful_registration(client: AsyncClient):
    response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == VALID_USER["name"]
    assert data["email"] == VALID_USER["email"]
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data
    assert "password_hash" not in data


async def test_duplicate_email(client: AsyncClient):
    first_response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    second_response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


async def test_invalid_email(client: AsyncClient):
    response = await client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "email": "invalid-email",
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_short_password_is_not_exposed(
    client: AsyncClient,
):
    invalid_password = "secret123"

    response = await client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "password": invalid_password,
        },
    )

    assert response.status_code == 422
    assert invalid_password not in response.text


async def test_registration_normalization(
    client: AsyncClient,
):
    response = await client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "name": "  Manusha  ",
            "email": "MANUSHA@example.com",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Manusha"
    assert response.json()["email"] == "manusha@example.com"


async def test_unexpected_fields(client: AsyncClient):
    response = await client.post(
        REGISTER_URL,
        json={
            **VALID_USER,
            "is_admin": True,
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_request_id_header(client: AsyncClient):
    response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4


async def test_error_request_id_matches_header(
    client: AsyncClient,
):
    response = await client.post(
        REGISTER_URL,
        json={},
    )

    assert response.status_code == 422

    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]


async def test_concurrent_duplicate_registration(
    client: AsyncClient,
):
    responses = await asyncio.gather(
        client.post(REGISTER_URL, json=VALID_USER),
        client.post(REGISTER_URL, json=VALID_USER),
    )

    status_codes = sorted(response.status_code for response in responses)

    assert status_codes == [201, 409]

    conflict_response = next(
        response for response in responses if response.status_code == 409
    )

    assert conflict_response.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


async def test_user_persisted_with_hashed_password(
    client: AsyncClient,
    db_session: AsyncSession,
):
    response = await client.post(
        REGISTER_URL,
        json=VALID_USER,
    )

    assert response.status_code == 201

    statement = select(User).where(User.email == VALID_USER["email"])

    result = await db_session.execute(statement)
    user = result.scalar_one()

    assert str(user.id) == response.json()["id"]
    assert user.name == VALID_USER["name"]
    assert user.email == VALID_USER["email"]
    assert user.is_active is True

    assert user.password_hash != VALID_USER["password"]
    assert user.password_hash.startswith("$argon2id$")

    assert verify_password(
        VALID_USER["password"],
        user.password_hash,
    )
