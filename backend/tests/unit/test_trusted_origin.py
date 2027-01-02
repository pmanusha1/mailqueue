import pytest
from fastapi import Request

from app.core.config import settings
from app.core.exceptions import UntrustedOriginError
from app.modules.auth.dependencies import validate_trusted_origin

TRUSTED_ORIGIN = "http://localhost:5173"


@pytest.fixture(autouse=True)
def configure_trusted_origin(monkeypatch):
    monkeypatch.setattr(
        settings,
        "frontend_url",
        TRUSTED_ORIGIN,
    )


def create_request(origin: str | None = None) -> Request:
    headers = []

    if origin is not None:
        headers.append((b"origin", origin.encode("utf-8")))

    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/auth/login",
            "headers": headers,
        }
    )


def test_trusted_origin_is_allowed():
    request = create_request(TRUSTED_ORIGIN)

    assert validate_trusted_origin(request) is None


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example.com",
        "http://localhost:3000",
        "https://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5173.evil.example.com",
        "http://localhost:5173/",
        "http://localhost:5173/login",
        "null",
        "",
        None,
    ],
)
def test_untrusted_origin_is_rejected(origin):
    request = create_request(origin)

    with pytest.raises(UntrustedOriginError):
        validate_trusted_origin(request)


def test_configured_production_origin(monkeypatch):
    monkeypatch.setattr(
        settings,
        "frontend_url",
        "https://mailqueue.example.com",
    )

    request = create_request("https://mailqueue.example.com")

    assert validate_trusted_origin(request) is None


def test_development_origin_rejected_in_production(
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "frontend_url",
        "https://mailqueue.example.com",
    )

    request = create_request(TRUSTED_ORIGIN)

    with pytest.raises(UntrustedOriginError):
        validate_trusted_origin(request)


def test_untrusted_origin_error_details():
    request = create_request("https://evil.example.com")

    with pytest.raises(UntrustedOriginError) as exc_info:
        validate_trusted_origin(request)

    assert exc_info.value.code == "UNTRUSTED_ORIGIN"
    assert exc_info.value.message == "Request origin is not allowed."
