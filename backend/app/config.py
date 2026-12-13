"""Application configuration loaded from environment variables (never from source code)."""
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Used ONLY in demo mode when JWT_SECRET is unset. Production refuses to issue or accept tokens without JWT_SECRET.
DEMO_JWT_SECRET = "demo-mode-only-signing-secret-not-for-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Enablement Platform"
    # demo: one-click sign-in as a seeded FICTIONAL persona (POST /api/auth/demo-login). Bind to localhost only.
    # production: demo-login is disabled; users sign in with email + password and receive a JWT.
    app_mode: Literal["demo", "production"] = "demo"
    database_url: str = "postgresql+psycopg://enablement:enablement_local_dev@localhost:5433/enablement"
    sample_data_dir: str = "../sample-data"

    jwt_secret: SecretStr | None = None
    jwt_issuer: str = "ai-enablement-platform"
    jwt_ttl_minutes: int = Field(default=60, ge=1, le=24 * 60)
    password_hash_iterations: int = Field(default=310_000, ge=1_000)

    # AI enablement assistant: "mock" (deterministic, offline, default) or any OpenAI-compatible /chat/completions API.
    ai_provider: Literal["mock", "openai_compatible"] = "mock"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: SecretStr | None = None
    ai_model: str = "gpt-4o-mini"
    ai_timeout_s: float = Field(default=20.0, gt=0, le=120)
    ai_max_input_chars: int = Field(default=2000, ge=50, le=20000)

    cors_origins: str = "http://localhost:5340,http://127.0.0.1:5340,http://localhost:8080"
    rate_limit_per_minute: int = Field(default=600, ge=1)
    login_rate_limit_per_minute: int = Field(default=20, ge=1)
    max_request_bytes: int = Field(default=1_000_000, ge=1024)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def signing_secret(self) -> str | None:
        if self.jwt_secret and len(self.jwt_secret.get_secret_value()) >= 32:
            return self.jwt_secret.get_secret_value()
        return DEMO_JWT_SECRET if self.app_mode == "demo" else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
