from functools import lru_cache
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../../.env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    auth_disabled: bool = False
    auth_jwt_issuer: str = ""
    auth_jwks_url: str = ""
    auth_jwt_audience: str = ""
    # Web origins allowed in the token's ``azp`` claim. Empty means the claim is not checked.
    auth_authorized_parties: list[str] = Field(default_factory=list)
    max_upload_bytes: int = 50 * 1024 * 1024
    max_docx_uncompressed_bytes: int = 200 * 1024 * 1024
    max_docx_zip_entries: int = 2000
    upload_ttl_seconds: int = 3600
    database_url: str = "postgresql+asyncpg://vtu:local-dev-only@localhost:5433/vtu_report_studio"
    redis_url: str = "redis://localhost:6379/0"
    storage_backend: str = "local"
    local_storage_path: str = "./private-storage"
    # DOC-003 worker. The database row is the queue; these control polling only.
    worker_poll_seconds: float = 2.0
    worker_batch_size: int = 10
    worker_stale_after_seconds: int = 900

    @model_validator(mode="after")
    def _auth_bypass_is_development_only(self) -> Self:
        if self.auth_disabled and self.app_env != "development":
            raise ValueError("AUTH_DISABLED is only allowed when APP_ENV=development")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
