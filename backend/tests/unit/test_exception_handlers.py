import json
from uuid import UUID, uuid4

import pytest
from fastapi import Request

from app.core.exception_handlers import (
    authentication_exception_handler,
    error_response,
    untrusted_origin_exception_handler,
)
from app.core.exceptions import (
    AccessTokenExpiredError,
    AppError,
    AuthenticationError,
    InvalidAccessTokenError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    RefreshTokenReuseError,
    SessionExpiredError,
    SessionRevokedError,
    UntrustedOriginError,
)

# ============================================================
# Test data
# ============================================================


AUTHENTICATION_ERRORS = [
    (
        InvalidCredentialsError,
        "INVALID_CREDENTIALS",
        "Invalid email or password.",
    ),
    (
        InvalidAccessTokenError,
        "INVALID_ACCESS_TOKEN",
        "Invalid access token.",
    ),
    (
        AccessTokenExpiredError,
        "ACCESS_TOKEN_EXPIRED",
        "Access token has expired.",
    ),
    (
        InvalidRefreshTokenError,
        "INVALID_REFRESH_TOKEN",
        "Invalid refresh token.",
    ),
    (
        SessionExpiredError,
        "SESSION_EXPIRED",
        "Session has expired. Please log in again.",
    ),
    (
        SessionRevokedError,
        "SESSION_REVOKED",
        "Session has been revoked. Please log in again.",
    ),
    (
        RefreshTokenReuseError,
        "REFRESH_TOKEN_REUSE",
        "Session is no longer valid. Please log in again.",
    ),
]


# ============================================================
# Request fixtures
# ============================================================


@pytest.fixture
def request_without_id() -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/auth/login",
            "headers": [],
        }
    )


@pytest.fixture
def request_with_id(request_without_id) -> Request:
    request_without_id.state.request_id = str(uuid4())

    return request_without_id


# ============================================================
# Authentication exception handler tests
# ============================================================


@pytest.mark.parametrize(
    ("exception_class", "expected_code", "expected_message"),
    AUTHENTICATION_ERRORS,
)
async def test_authentication_exception_response(
    request_with_id,
    exception_class,
    expected_code,
    expected_message,
):
    # Arrange
    exc = exception_class()

    # Act
    response = await authentication_exception_handler(
        request_with_id,
        exc,
    )

    body = json.loads(response.body)

    # Assert
    assert response.status_code == 401
    assert body["error"]["code"] == expected_code
    assert body["error"]["message"] == expected_message
    assert body["error"]["details"] is None

    assert body["error"]["request_id"] == request_with_id.state.request_id

    assert response.headers["X-Request-ID"] == request_with_id.state.request_id

    assert response.headers["Cache-Control"] == "no-store"


# ============================================================
# Bearer authentication header tests
# ============================================================


@pytest.mark.parametrize(
    "exception_class",
    [
        InvalidAccessTokenError,
        AccessTokenExpiredError,
    ],
)
async def test_access_token_errors_include_bearer_header(
    request_with_id,
    exception_class,
):
    # Arrange
    exc = exception_class()

    # Act
    response = await authentication_exception_handler(
        request_with_id,
        exc,
    )

    # Assert
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "exception_class",
    [
        InvalidCredentialsError,
        InvalidRefreshTokenError,
        SessionExpiredError,
        SessionRevokedError,
        RefreshTokenReuseError,
    ],
)
async def test_non_bearer_errors_do_not_include_bearer_header(
    request_with_id,
    exception_class,
):
    # Arrange
    exc = exception_class()

    # Act
    response = await authentication_exception_handler(
        request_with_id,
        exc,
    )

    # Assert
    assert response.status_code == 401
    assert "WWW-Authenticate" not in response.headers


# ============================================================
# Untrusted origin exception handler tests
# ============================================================


async def test_untrusted_origin_exception_response(
    request_with_id,
):
    # Arrange
    exc = UntrustedOriginError()

    # Act
    response = await untrusted_origin_exception_handler(
        request_with_id,
        exc,
    )

    body = json.loads(response.body)

    # Assert
    assert response.status_code == 403
    assert body["error"]["code"] == "UNTRUSTED_ORIGIN"
    assert body["error"]["message"] == "Request origin is not allowed."
    assert body["error"]["details"] is None

    assert body["error"]["request_id"] == request_with_id.state.request_id

    assert response.headers["X-Request-ID"] == request_with_id.state.request_id

    assert response.headers["Cache-Control"] == "no-store"
    assert "WWW-Authenticate" not in response.headers


# ============================================================
# Common error response builder tests
# ============================================================


def test_error_response_structure(request_with_id):
    # Act
    response = error_response(
        request_with_id,
        status_code=400,
        code="TEST_ERROR",
        message="Test error message.",
    )

    body = json.loads(response.body)

    # Assert
    assert response.status_code == 400

    assert body == {
        "error": {
            "code": "TEST_ERROR",
            "message": "Test error message.",
            "details": None,
            "request_id": request_with_id.state.request_id,
        }
    }

    assert response.headers["Content-Type"] == "application/json"


def test_error_response_preserves_request_id(
    request_with_id,
):
    # Act
    response = error_response(
        request_with_id,
        status_code=400,
        code="TEST_ERROR",
        message="Test error.",
    )

    body = json.loads(response.body)

    # Assert
    assert body["error"]["request_id"] == request_with_id.state.request_id

    assert response.headers["X-Request-ID"] == request_with_id.state.request_id


def test_error_response_generates_missing_request_id(
    request_without_id,
):
    # Act
    response = error_response(
        request_without_id,
        status_code=400,
        code="TEST_ERROR",
        message="Test error.",
    )

    body = json.loads(response.body)
    request_id = body["error"]["request_id"]

    # Assert
    assert UUID(request_id).version == 4
    assert response.headers["X-Request-ID"] == request_id


def test_error_response_preserves_custom_headers(
    request_with_id,
):
    # Act
    response = error_response(
        request_with_id,
        status_code=429,
        code="RATE_LIMIT_EXCEEDED",
        message="Too many requests.",
        headers={
            "Retry-After": "60",
            "Cache-Control": "no-store",
        },
    )

    # Assert
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert response.headers["Cache-Control"] == "no-store"

    assert response.headers["X-Request-ID"] == request_with_id.state.request_id


def test_error_response_preserves_validation_details(
    request_with_id,
):
    # Arrange
    details = [
        {
            "field": "body.email",
            "message": "Invalid field value.",
            "type": "value_error",
        }
    ]

    # Act
    response = error_response(
        request_with_id,
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed.",
        details=details,
    )

    body = json.loads(response.body)

    # Assert
    assert response.status_code == 422
    assert body["error"]["details"] == details


def test_error_response_does_not_override_request_id(
    request_with_id,
):
    # Act
    response = error_response(
        request_with_id,
        status_code=400,
        code="TEST_ERROR",
        message="Test error.",
        headers={
            "X-Request-ID": "incorrect-request-id",
        },
    )

    body = json.loads(response.body)

    # Assert
    assert response.headers["X-Request-ID"] == request_with_id.state.request_id

    assert body["error"]["request_id"] == request_with_id.state.request_id


# ============================================================
# Exception inheritance tests
# ============================================================


@pytest.mark.parametrize(
    "exception_class",
    [item[0] for item in AUTHENTICATION_ERRORS],
)
def test_authentication_exception_inheritance(
    exception_class,
):
    # Arrange
    exc = exception_class()

    # Assert
    assert isinstance(exc, AuthenticationError)
    assert isinstance(exc, AppError)
    assert isinstance(exc, Exception)


def test_untrusted_origin_exception_inheritance():
    # Arrange
    exc = UntrustedOriginError()

    # Assert
    assert isinstance(exc, AppError)
    assert isinstance(exc, Exception)
    assert not isinstance(exc, AuthenticationError)
