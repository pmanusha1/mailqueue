import logging
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from app.core.exceptions import (
    AccessTokenExpiredError,
    AuthenticationError,
    EmailAlreadyExistsError,
    InvalidAccessTokenError,
    UntrustedOriginError,
)

logger = logging.getLogger(__name__)


# ============================================================
# Common error response builder
# ============================================================


def error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, object]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = getattr(
        request.state,
        "request_id",
        str(uuid4()),
    )

    response_headers = {
        **(headers or {}),
        "X-Request-ID": request_id,
    }

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": request_id,
            }
        },
        headers=response_headers,
    )


# ============================================================
# Registration exception handler
# ============================================================


async def email_already_exists_handler(
    request: Request,
    exc: EmailAlreadyExistsError,
) -> JSONResponse:
    return error_response(
        request,
        status_code=status.HTTP_409_CONFLICT,
        code=exc.code,
        message=exc.message,
    )


# ============================================================
# Authentication exception handler
# ============================================================


async def authentication_exception_handler(
    request: Request,
    exc: AuthenticationError,
) -> JSONResponse:
    headers = {
        "Cache-Control": "no-store",
    }

    if isinstance(
        exc,
        (InvalidAccessTokenError, AccessTokenExpiredError),
    ):
        headers["WWW-Authenticate"] = "Bearer"

    return error_response(
        request,
        status_code=status.HTTP_401_UNAUTHORIZED,
        code=exc.code,
        message=exc.message,
        headers=headers,
    )


# ============================================================
# Request origin exception handler
# ============================================================


async def untrusted_origin_exception_handler(
    request: Request,
    exc: UntrustedOriginError,
) -> JSONResponse:
    return error_response(
        request,
        status_code=status.HTTP_403_FORBIDDEN,
        code=exc.code,
        message=exc.message,
        headers={"Cache-Control": "no-store"},
    )


# ============================================================
# Request validation exception handler
# ============================================================


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "message": "Invalid field value.",
            "type": error["type"],
        }
        for error in exc.errors()
    ]

    return error_response(
        request,
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message="Request validation failed.",
        details=details,
    )


# ============================================================
# Database exception handler
# ============================================================


async def database_exception_handler(
    request: Request,
    exc: OperationalError | SQLAlchemyTimeoutError,
) -> JSONResponse:
    logger.error(
        "Database operation failed: %s",
        type(exc).__name__,
    )

    return error_response(
        request,
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        code="DATABASE_UNAVAILABLE",
        message="Database is temporarily unavailable.",
    )


# ============================================================
# Unexpected exception handler
# ============================================================


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "Unexpected application error: %s",
        type(exc).__name__,
    )

    return error_response(
        request,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred.",
    )


# ============================================================
# Register exception handlers
# ============================================================


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        EmailAlreadyExistsError,
        email_already_exists_handler,
    )

    app.add_exception_handler(
        AuthenticationError,
        authentication_exception_handler,
    )

    app.add_exception_handler(
        UntrustedOriginError,
        untrusted_origin_exception_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )

    app.add_exception_handler(
        OperationalError,
        database_exception_handler,
    )

    app.add_exception_handler(
        SQLAlchemyTimeoutError,
        database_exception_handler,
    )

    app.add_exception_handler(
        Exception,
        unexpected_exception_handler,
    )
