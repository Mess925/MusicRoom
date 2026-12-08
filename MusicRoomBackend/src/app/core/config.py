from functools import lru_cache

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Music Room API"
    api_version: str = Field(default="0.1.0")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)

    # Interactive API reference. Turn off in public deployments if the docs
    # should not be reachable.
    docs_enabled: bool = Field(default=True)
    docs_url: str = Field(default="/docs")
    redoc_url: str = Field(default="/redoc")
    openapi_url: str = Field(default="/openapi.json")

    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://musicroom:musicroom@postgres:5432/musicroom"
    )
    db_echo: bool = Field(default=False)
    db_pool_size: int = Field(default=5)
    db_max_overflow: int = Field(default=10)

    redis_url: RedisDsn = Field(default="redis://redis:6379/0")

    # Signs access tokens. No default, so no deployment can run on a public one.
    # The API refuses to start without it; migrations do not need it.
    jwt_secret: SecretStr | None = Field(default=None, min_length=32)
    access_token_ttl_minutes: int = Field(default=15)
    refresh_token_ttl_days: int = Field(default=30)
    signin_max_attempts: int = Field(default=10)
    signin_window_seconds: int = Field(default=900)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
