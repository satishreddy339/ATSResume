"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root is four levels up from this file: web/backend/app/config.py
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV = REPO_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV) if DEFAULT_ENV.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ATSResume — Local-First AI Resume Analyzer & ATS Builder"
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000)
    app_env: str = Field(default="development")
    app_debug: bool = Field(default=False)

    # Optional bearer token to protect LAN / Android -> local backend requests
    local_auth_token: str = Field(default="")

    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
    )

    # Storage
    data_dir: str = Field(default=str(REPO_ROOT / "data"))
    sqlite_db_path: str = Field(default=str(REPO_ROOT / "data" / "atsresume.db"))
    temp_file_ttl_minutes: int = Field(default=60, ge=1, le=10080)
    max_upload_size_mb: int = Field(default=15, ge=1, le=50)
    rate_limit_per_minute: int = Field(default=120, ge=10, le=1000)

    # Primary AI Provider: Google Gemini (official google-genai SDK)
    gemini_api_key: str = Field(default="")
    gemini_default_model: str = Field(default="gemini-3.8-flash")

    # Optional secondary providers
    openai_api_key: str = Field(default="")
    anthropic_api_key: str = Field(default="")
    groq_api_key: str = Field(default="")
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    custom_openai_base_url: str = Field(default="")
    custom_openai_api_key: str = Field(default="")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir)
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p

    @property
    def db_path(self) -> Path:
        p = Path(self.sqlite_db_path)
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p

    @property
    def uploads_dir(self) -> Path:
        return self.data_path / "uploads"

    @property
    def exports_dir(self) -> Path:
        return self.data_path / "exports"

    @property
    def shared_dir(self) -> Path:
        return REPO_ROOT / "shared"

    @property
    def frontend_dist_dir(self) -> Path:
        return REPO_ROOT / "web" / "frontend" / "dist"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_dirs(self) -> None:
        self.data_path.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    # Allow runtime override of DATA_DIR/SQLITE_DB_PATH via os.environ (useful in tests)
    if os.environ.get("DATA_DIR"):
        settings.data_dir = os.environ["DATA_DIR"]
    if os.environ.get("SQLITE_DB_PATH"):
        settings.sqlite_db_path = os.environ["SQLITE_DB_PATH"]
    settings.ensure_dirs()
    return settings
