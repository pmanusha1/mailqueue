from typing import Literal, Self

from pydantic import (
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # Application configuration
    app_name: str = "MailQueue"
    app_version: str = "0.1.0"
    app_env: Literal[
        "development",
        "testing",
        "production",
    ] = "development"
    debug: bool = False

    # Frontend configuration
    frontend_url: str = "http://localhost:5173"

    # Database configuration
    database_url: str
    test_database_url: str | None = None

    # JWT configuration
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = "mailqueue"
    jwt_audience: str = "mailqueue-api"

    # Token expiration
    access_token_expire_minutes: int = Field(
        default=15,
        ge=1,
        le=60,
    )
    refresh_token_expire_days: int = Field(
        default=7,
        ge=1,
        le=30,
    )

    # Cookie configuration
    cookie_secure: bool = False
    cookie_samesite: Literal[
        "lax",
        "strict",
        "none",
    ] = "lax"
    refresh_cookie_name: str = "refresh_token"
    refresh_cookie_path: str = "/api/v1/auth"

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(
        cls,
        value: SecretStr,
    ) -> SecretStr:
        secret = value.get_secret_value()

        if len(secret.encode("utf-8")) < 32:
            raise ValueError("JWT secret must be at least 32 bytes long.")

        return value

    @model_validator(mode="after")
    def validate_security_settings(self) -> Self:
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("SameSite=None requires Secure cookies.")

        if self.app_env == "production":
            if self.debug:
                raise ValueError("Debug must be disabled in production.")

            if not self.cookie_secure:
                raise ValueError("Secure cookies are required in production.")

            if not self.frontend_url.startswith("https://"):
                raise ValueError("Frontend must use HTTPS in production.")

        return self


settings = Settings()
