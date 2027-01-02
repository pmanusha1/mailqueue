from datetime import UTC, datetime

from fastapi import Request, Response

from app.core.config import settings


def set_refresh_cookie(
    response: Response,
    *,
    refresh_token: str,
    expires_at: datetime,
) -> None:
    if expires_at.utcoffset() is None:
        raise ValueError("Session expiration must be timezone-aware.")

    # 1. Calculate remaining lifetime in seconds
    remaining = expires_at - datetime.now(tz=UTC)
    remaining_seconds = int(remaining.total_seconds())

    # 2. Raise ValueError if lifetime is not positive
    if remaining_seconds <= 0:
        raise ValueError("Refresh token lifetime must be positive")

    # 3. Set cookie using response.set_cookie()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        max_age=remaining_seconds,
        path=settings.refresh_cookie_path,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )


def get_refresh_cookie(request: Request) -> str | None:
    return request.cookies.get(settings.refresh_cookie_name)


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
