from datetime import UTC, datetime, timedelta
from http.cookies import Morsel, SimpleCookie

import pytest
from fastapi import Request, Response

from app.core.config import settings
from app.modules.auth.cookies import (
    clear_refresh_cookie,
    get_refresh_cookie,
    set_refresh_cookie,
)

TEST_REFRESH_TOKEN = "sample-refresh-token"


# ============================================================
# Helpers
# ============================================================


def parse_cookie(response: Response) -> Morsel:
    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    return cookies[settings.refresh_cookie_name]


def create_request(cookie_header: str | None = None) -> Request:
    headers = []

    if cookie_header is not None:
        headers.append((b"cookie", cookie_header.encode("utf-8")))

    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/auth/refresh",
            "headers": headers,
        }
    )


# ============================================================
# Set refresh cookie tests
# ============================================================


def test_set_refresh_cookie():
    response = Response()
    expires_at = datetime.now(UTC) + timedelta(days=7)

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=expires_at,
    )

    cookie = parse_cookie(response)

    assert cookie.value == TEST_REFRESH_TOKEN
    assert cookie["httponly"] is True
    assert cookie["path"] == settings.refresh_cookie_path
    assert cookie["samesite"] == settings.cookie_samesite
    assert cookie["domain"] == ""


@pytest.mark.parametrize("secure", [True, False])
def test_set_refresh_cookie_secure_attribute(
    monkeypatch,
    secure,
):
    monkeypatch.setattr(settings, "cookie_secure", secure)

    response = Response()

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    cookie = parse_cookie(response)

    assert bool(cookie["secure"]) is secure


@pytest.mark.parametrize("samesite", ["lax", "strict", "none"])
def test_set_refresh_cookie_samesite_attribute(
    monkeypatch,
    samesite,
):
    monkeypatch.setattr(settings, "cookie_secure", True)
    monkeypatch.setattr(settings, "cookie_samesite", samesite)

    response = Response()

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    cookie = parse_cookie(response)

    assert cookie["samesite"] == samesite


def test_set_refresh_cookie_uses_configured_name(monkeypatch):
    monkeypatch.setattr(
        settings,
        "refresh_cookie_name",
        "custom_refresh_token",
    )

    response = Response()

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    assert "custom_refresh_token" in cookies
    assert cookies["custom_refresh_token"].value == TEST_REFRESH_TOKEN


def test_set_refresh_cookie_uses_configured_path(monkeypatch):
    monkeypatch.setattr(
        settings,
        "refresh_cookie_path",
        "/custom/auth",
    )

    response = Response()

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    cookie = parse_cookie(response)

    assert cookie["path"] == "/custom/auth"


@pytest.mark.parametrize(
    "lifetime_seconds",
    [
        7 * 24 * 60 * 60,
        3 * 24 * 60 * 60,
        60,
    ],
)
def test_set_refresh_cookie_remaining_lifetime(
    lifetime_seconds,
):
    response = Response()

    expires_at = datetime.now(UTC) + timedelta(seconds=lifetime_seconds)

    set_refresh_cookie(
        response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=expires_at,
    )

    cookie = parse_cookie(response)
    max_age = int(cookie["max-age"])

    assert lifetime_seconds - 2 <= max_age <= lifetime_seconds
    assert max_age > 0


def test_set_refresh_cookie_rejects_expired_session():
    response = Response()
    expires_at = datetime.now(UTC) - timedelta(seconds=1)

    with pytest.raises(
        ValueError,
        match="Refresh token lifetime must be positive",
    ):
        set_refresh_cookie(
            response,
            refresh_token=TEST_REFRESH_TOKEN,
            expires_at=expires_at,
        )

    assert "set-cookie" not in response.headers


def test_set_refresh_cookie_rejects_zero_lifetime():
    response = Response()
    expires_at = datetime.now(UTC)

    with pytest.raises(
        ValueError,
        match="Refresh token lifetime must be positive",
    ):
        set_refresh_cookie(
            response,
            refresh_token=TEST_REFRESH_TOKEN,
            expires_at=expires_at,
        )

    assert "set-cookie" not in response.headers


def test_set_refresh_cookie_rejects_naive_datetime():
    response = Response()

    expires_at = (datetime.now(UTC) + timedelta(days=7)).replace(tzinfo=None)

    with pytest.raises(
        ValueError,
        match="Session expiration must be timezone-aware",
    ):
        set_refresh_cookie(
            response,
            refresh_token=TEST_REFRESH_TOKEN,
            expires_at=expires_at,
        )

    assert "set-cookie" not in response.headers


# ============================================================
# Get refresh cookie tests
# ============================================================


def test_get_refresh_cookie():
    request = create_request(f"{settings.refresh_cookie_name}={TEST_REFRESH_TOKEN}")

    result = get_refresh_cookie(request)

    assert result == TEST_REFRESH_TOKEN


def test_get_refresh_cookie_returns_none_when_missing():
    request = create_request()

    assert get_refresh_cookie(request) is None


def test_get_refresh_cookie_ignores_unrelated_cookie():
    request = create_request("theme=dark")

    assert get_refresh_cookie(request) is None


def test_get_refresh_cookie_with_multiple_cookies():
    request = create_request(
        f"theme=dark; {settings.refresh_cookie_name}={TEST_REFRESH_TOKEN}; language=en"
    )

    assert get_refresh_cookie(request) == TEST_REFRESH_TOKEN


def test_get_refresh_cookie_uses_configured_name(monkeypatch):
    monkeypatch.setattr(
        settings,
        "refresh_cookie_name",
        "custom_refresh_token",
    )

    request = create_request(f"custom_refresh_token={TEST_REFRESH_TOKEN}")

    assert get_refresh_cookie(request) == TEST_REFRESH_TOKEN


def test_get_refresh_cookie_returns_empty_value():
    request = create_request(f'{settings.refresh_cookie_name}=""')

    assert get_refresh_cookie(request) == ""


# ============================================================
# Clear refresh cookie tests
# ============================================================


def test_clear_refresh_cookie():
    response = Response()

    clear_refresh_cookie(response)

    cookie = parse_cookie(response)

    assert cookie.value == ""
    assert cookie["max-age"] == "0"
    assert cookie["expires"] != ""
    assert cookie["path"] == settings.refresh_cookie_path
    assert cookie["domain"] == ""
    assert cookie["httponly"] is True
    assert cookie["samesite"] == settings.cookie_samesite


@pytest.mark.parametrize("secure", [True, False])
def test_clear_refresh_cookie_secure_attribute(
    monkeypatch,
    secure,
):
    monkeypatch.setattr(settings, "cookie_secure", secure)

    response = Response()

    clear_refresh_cookie(response)

    cookie = parse_cookie(response)

    assert bool(cookie["secure"]) is secure


def test_clear_refresh_cookie_uses_configured_name(
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "refresh_cookie_name",
        "custom_refresh_token",
    )

    response = Response()

    clear_refresh_cookie(response)

    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    assert "custom_refresh_token" in cookies
    assert cookies["custom_refresh_token"]["max-age"] == "0"


def test_clear_refresh_cookie_uses_configured_path(
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "refresh_cookie_path",
        "/custom/auth",
    )

    response = Response()

    clear_refresh_cookie(response)

    cookie = parse_cookie(response)

    assert cookie["path"] == "/custom/auth"


def test_set_and_clear_cookie_attributes_match():
    set_response = Response()
    clear_response = Response()

    set_refresh_cookie(
        set_response,
        refresh_token=TEST_REFRESH_TOKEN,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    clear_refresh_cookie(clear_response)

    original_cookie = parse_cookie(set_response)
    deleted_cookie = parse_cookie(clear_response)

    assert original_cookie.key == deleted_cookie.key

    for attribute in (
        "path",
        "domain",
        "secure",
        "httponly",
        "samesite",
    ):
        assert original_cookie[attribute] == deleted_cookie[attribute]

    assert deleted_cookie.value == ""
    assert deleted_cookie["max-age"] == "0"
