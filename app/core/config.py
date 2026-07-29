from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

EnvironmentName = Literal["development", "testing", "production"]


class Settings(BaseSettings):
    app_name: str = Field(default="AI Voice Studio", alias="APP_NAME")
    app_version: str = Field(default="13.0.0", alias="APP_VERSION")
    app_environment: EnvironmentName = Field(
        default="development",
        alias="APP_ENV",
    )
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    api_docs_enabled: bool = Field(default=True, alias="API_DOCS_ENABLED")
    production_validation_enabled: bool = Field(
        default=True,
        alias="PRODUCTION_VALIDATION_ENABLED",
    )
    metrics_enabled: bool = Field(default=True, alias="METRICS_ENABLED")
    hsts_enabled: bool = Field(default=False, alias="HSTS_ENABLED")
    hsts_max_age_seconds: int = Field(
        default=31_536_000,
        ge=300,
        le=63_072_000,
        alias="HSTS_MAX_AGE_SECONDS",
    )

    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, ge=1, le=65535, alias="PORT")

    secret_key: str = Field(min_length=32, alias="SECRET_KEY")

    access_token_expire_minutes: int = Field(
        default=30,
        ge=1,
        le=1440,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )

    refresh_token_expire_days: int = Field(
        default=30,
        ge=1,
        le=365,
        alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )

    login_max_failed_attempts: int = Field(
        default=5,
        ge=1,
        le=20,
        alias="LOGIN_MAX_FAILED_ATTEMPTS",
    )

    login_lockout_minutes: int = Field(
        default=15,
        ge=1,
        le=1440,
        alias="LOGIN_LOCKOUT_MINUTES",
    )

    database_url: str = Field(
        default="sqlite+aiosqlite:///./database.db",
        alias="DATABASE_URL",
    )

    log_level: Literal[
        "CRITICAL",
        "ERROR",
        "WARNING",
        "INFO",
        "DEBUG",
    ] = Field(default="INFO", alias="LOG_LEVEL")

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ],
        alias="CORS_ORIGINS",
    )

    storage_root: str = Field(default="./storage", alias="STORAGE_ROOT")
    tts_chunk_size: int = Field(default=500, ge=100, le=5000, alias="TTS_CHUNK_SIZE")

    default_job_timeout_seconds: int = Field(
        default=900,
        ge=1,
        le=86400,
        alias="DEFAULT_JOB_TIMEOUT_SECONDS",
    )
    default_job_max_retries: int = Field(default=2, ge=0, le=10, alias="DEFAULT_JOB_MAX_RETRIES")
    job_worker_count: int = Field(default=1, ge=1, le=32, alias="JOB_WORKER_COUNT")
    job_worker_shutdown_timeout_seconds: float = Field(
        default=30.0,
        gt=0.0,
        le=300.0,
        alias="JOB_WORKER_SHUTDOWN_TIMEOUT_SECONDS",
    )

    document_max_upload_bytes: int = Field(
        default=25 * 1024 * 1024,
        ge=1024,
        le=200 * 1024 * 1024,
        alias="DOCUMENT_MAX_UPLOAD_BYTES",
    )

    elevenlabs_api_key: str = Field(
        default="",
        alias="ELEVENLABS_API_KEY",
    )

    engine_timeout_seconds: float = Field(
        default=120.0,
        gt=0.0,
        le=3600.0,
        alias="ENGINE_TIMEOUT_SECONDS",
    )
    engine_max_attempts: int = Field(default=3, ge=1, le=10, alias="ENGINE_MAX_ATTEMPTS")
    engine_max_concurrency: int = Field(
        default=2,
        ge=1,
        le=64,
        alias="ENGINE_MAX_CONCURRENCY",
    )
    engine_circuit_failure_threshold: int = Field(
        default=5,
        ge=1,
        le=100,
        alias="ENGINE_CIRCUIT_FAILURE_THRESHOLD",
    )
    engine_circuit_recovery_seconds: float = Field(
        default=30.0,
        gt=0.0,
        le=3600.0,
        alias="ENGINE_CIRCUIT_RECOVERY_SECONDS",
    )
    synthesis_cache_enabled: bool = Field(default=True, alias="SYNTHESIS_CACHE_ENABLED")
    default_max_characters: int = Field(
        default=50_000, ge=1, le=500_000, alias="DEFAULT_MAX_CHARACTERS"
    )
    hard_max_characters: int = Field(
        default=500_000, ge=50_000, le=500_000, alias="HARD_MAX_CHARACTERS"
    )
    engine_prefer_quality: bool = Field(default=False, alias="ENGINE_PREFER_QUALITY")
    engine_plugin_modules: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        alias="ENGINE_PLUGIN_MODULES",
    )
    engine_load_entry_points: bool = Field(default=True, alias="ENGINE_LOAD_ENTRY_POINTS")
    engine_plugin_strict_startup: bool = Field(
        default=False,
        alias="ENGINE_PLUGIN_STRICT_STARTUP",
    )
    model_root: str = Field(default="./storage/models", alias="MODEL_ROOT")
    model_download_timeout_seconds: float = Field(
        default=300.0,
        gt=0.0,
        le=7200.0,
        alias="MODEL_DOWNLOAD_TIMEOUT_SECONDS",
    )
    kokoro_enabled: bool = Field(default=False, alias="KOKORO_ENABLED")
    kokoro_lang_code: str = Field(default="a", alias="KOKORO_LANG_CODE")
    kokoro_device: Literal["auto", "cpu", "cuda"] = Field(
        default="auto",
        alias="KOKORO_DEVICE",
    )
    kokoro_default_voice: str = Field(default="af_heart", alias="KOKORO_DEFAULT_VOICE")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            origins = [origin.strip() for origin in value.split(",") if origin.strip()]

            if not origins:
                raise ValueError("CORS_ORIGINS must contain at least one URL")

            return origins

        return value

    @field_validator("engine_plugin_modules", mode="before")
    @classmethod
    def parse_engine_plugin_modules(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def is_development(self) -> bool:
        return self.app_environment == "development"

    @property
    def is_testing(self) -> bool:
        return self.app_environment == "testing"

    @property
    def is_production(self) -> bool:
        return self.app_environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
