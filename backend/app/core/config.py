from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MailQueue"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = False
    frontend_url: str = "http://localhost:5173"

    database_url: str
    test_database_url: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
