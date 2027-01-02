import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.exceptions import AccessTokenExpiredError, InvalidAccessTokenError

password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hasher.hash("dummy_password")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    return password_hasher.verify(
        plain_password,
        hashed_password,
    )


def verify_and_update_password(
    plain_password: str,
    hashed_password: str,
) -> tuple[bool, str | None]:
    return password_hasher.verify_and_update(
        plain_password,
        hashed_password,
    )


def create_access_token(
    user_id: UUID,
    session_expires_at: datetime | None = None,
) -> str:
    # Step 1: Get current UTC time
    now = datetime.now(UTC)

    # Step 2: Calculate expiration
    expires_at = now + timedelta(
        minutes=settings.access_token_expire_minutes
    )  # Example expiration time of 15 minutes

    # Step 3: Apply session expiration cap
    if session_expires_at is not None:
        if session_expires_at.utcoffset() is None:
            raise ValueError("Session expiration must be timezone-aware.")

        expires_at = min(expires_at, session_expires_at)

    # Step 4: Validate expiration
    if int(expires_at.timestamp()) <= int(now.timestamp()):
        raise ValueError("Access token expiration must be in the future.")

    # Step 5: Construct JWT payload

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires_at,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(uuid4()),  # Unique identifier for the token
    }

    # Step 6: Encode and return JWT
    access_token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    return access_token


def decode_access_token(token: str) -> UUID:
    try:
        # Step 1: Decode JWT and validate standard claims
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={
                "require": ["exp", "iat", "sub", "iss", "aud", "type", "jti"],
                "verify_exp": True,
            },
        )

        # Step 2: Validate token type
        if payload["type"] != "access":
            raise jwt.InvalidTokenError("Invalid token type.")

        # Step 3: Convert subject to UUID and return
        user_id = UUID(payload["sub"])
        return user_id

    except jwt.ExpiredSignatureError as exc:
        raise AccessTokenExpiredError() from exc

    except (jwt.InvalidTokenError, ValueError) as exc:
        raise InvalidAccessTokenError() from exc


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)  # Generates a secure random token


def hash_refresh_token(token: str) -> str:
    # Step 1: Convert token into bytes
    token_bytes = token.encode("utf-8")

    # Step 2: Calculate SHA-256 hash
    hash_object = hashlib.sha256(token_bytes)

    # Step 3: Return hexadecimal representation
    return hash_object.hexdigest()
