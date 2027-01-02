from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import (
    AccessTokenExpiredError,
    InvalidAccessTokenError,
)
from app.core.security import (
    create_access_token,
    decode_access_token,
)

# ============================================================
# Test helpers
# ============================================================


def decode_payload(token: str) -> dict:
    return jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
    )


def encode_payload(
    payload: dict,
    secret: str | None = None,
) -> str:
    return jwt.encode(
        payload,
        secret if secret is not None else settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


@pytest.fixture
def valid_payload() -> dict:
    now = datetime.now(UTC)

    return {
        "sub": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(uuid4()),
    }


# ============================================================
# Access token generation tests
# ============================================================


def test_access_token_is_non_empty_string():
    # Arrange
    user_id = uuid4()

    # Act
    token = create_access_token(user_id)

    # Assert
    assert isinstance(token, str)
    assert len(token) > 0


def test_access_token_has_three_segments():
    # Arrange
    user_id = uuid4()

    # Act
    token = create_access_token(user_id)
    segments = token.split(".")

    # Assert
    assert len(segments) == 3
    assert all(segments)


def test_access_token_contains_correct_claims():
    # Arrange
    user_id = uuid4()

    # Act
    token = create_access_token(user_id)
    payload = decode_payload(token)

    # Assert: Identity and metadata
    assert payload["sub"] == str(user_id)
    assert payload["iss"] == settings.jwt_issuer
    assert payload["aud"] == settings.jwt_audience
    assert payload["type"] == "access"

    # Assert: Timestamps
    assert isinstance(payload["iat"], int)
    assert isinstance(payload["exp"], int)
    assert payload["exp"] > payload["iat"]

    # Assert: Token identifier
    assert isinstance(payload["jti"], str)
    assert UUID(payload["jti"]).version == 4


def test_access_token_has_correct_default_expiration():
    # Arrange
    user_id = uuid4()

    # Act
    token = create_access_token(user_id)
    payload = decode_payload(token)

    actual_lifetime = payload["exp"] - payload["iat"]
    expected_lifetime = settings.access_token_expire_minutes * 60

    # Assert
    assert actual_lifetime == expected_lifetime


def test_access_token_respects_session_expiration():
    # Arrange
    user_id = uuid4()
    session_expires_at = datetime.now(UTC) + timedelta(seconds=30)

    # Act
    token = create_access_token(
        user_id,
        session_expires_at=session_expires_at,
    )

    payload = decode_payload(token)

    # Assert
    expected_expiration = int(session_expires_at.timestamp())

    assert payload["exp"] == expected_expiration
    assert 0 < payload["exp"] - payload["iat"] <= 30


def test_access_token_rejects_expired_session():
    # Arrange
    user_id = uuid4()
    session_expires_at = datetime.now(UTC) - timedelta(minutes=5)

    # Act & Assert
    with pytest.raises(
        ValueError,
        match="Access token expiration must be in the future",
    ):
        create_access_token(
            user_id,
            session_expires_at=session_expires_at,
        )


def test_access_token_rejects_timezone_naive_expiration():
    # Arrange
    user_id = uuid4()
    session_expires_at = datetime.now() + timedelta(minutes=5)

    # Act & Assert
    with pytest.raises(
        ValueError,
        match="Session expiration must be timezone-aware",
    ):
        create_access_token(
            user_id,
            session_expires_at=session_expires_at,
        )


# ============================================================
# Access token validation tests
# ============================================================


def test_decode_valid_access_token():
    # Arrange
    user_id = uuid4()
    token = create_access_token(user_id)

    # Act
    decoded_user_id = decode_access_token(token)

    # Assert
    assert isinstance(decoded_user_id, UUID)
    assert decoded_user_id == user_id


def test_decode_expired_access_token(valid_payload):
    # Arrange
    now = datetime.now(UTC)

    valid_payload["iat"] = now - timedelta(minutes=30)
    valid_payload["exp"] = now - timedelta(minutes=15)

    token = encode_payload(valid_payload)

    # Act & Assert
    with pytest.raises(AccessTokenExpiredError):
        decode_access_token(token)


def test_decode_tampered_access_token():
    # Arrange
    token = create_access_token(uuid4())

    header, payload, signature = token.split(".")

    replacement = "A" if signature[0] != "A" else "B"

    tampered_signature = replacement + signature[1:]

    tampered_token = f"{header}.{payload}.{tampered_signature}"

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(tampered_token)


def test_decode_token_signed_with_wrong_secret(valid_payload):
    # Arrange
    wrong_secret = settings.jwt_secret_key.get_secret_value() + "-different-secret"

    token = encode_payload(
        valid_payload,
        secret=wrong_secret,
    )

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


def test_decode_unsigned_access_token(valid_payload):
    # Arrange
    token = jwt.encode(
        valid_payload,
        key="",
        algorithm="none",
    )

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


def test_decode_token_with_future_issued_at(valid_payload):
    # Arrange
    now = datetime.now(UTC)

    valid_payload["iat"] = now + timedelta(minutes=5)
    valid_payload["exp"] = now + timedelta(minutes=20)

    token = encode_payload(valid_payload)

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


@pytest.mark.parametrize(
    ("claim", "invalid_value"),
    [
        ("iss", "invalid-issuer"),
        ("aud", "invalid-audience"),
        ("type", "refresh"),
        ("sub", "not-a-valid-uuid"),
    ],
)
def test_decode_token_with_invalid_claim(
    valid_payload,
    claim,
    invalid_value,
):
    # Arrange
    valid_payload[claim] = invalid_value
    token = encode_payload(valid_payload)

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


@pytest.mark.parametrize(
    "missing_claim",
    [
        "sub",
        "iat",
        "exp",
        "iss",
        "aud",
        "type",
        "jti",
    ],
)
def test_decode_token_with_missing_claim(
    valid_payload,
    missing_claim,
):
    # Arrange
    valid_payload.pop(missing_claim)
    token = encode_payload(valid_payload)

    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


@pytest.mark.parametrize(
    "malformed_token",
    [
        "",
        "not-a-valid-jwt",
    ],
)
def test_decode_malformed_access_token(malformed_token):
    # Act & Assert
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(malformed_token)
