"""Application configuration.

Typed settings loaded from environment variables (and an optional ``.env`` file)
using pydantic-settings. Access via ``get_settings()`` (cached) or the module
level ``settings`` object. Nothing here is business logic — it is cross-cutting
configuration used by every layer.
"""

from functools import lru_cache
from typing import Annotated

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Case-insensitive markers of a placeholder/development JWT secret. In
# production the secret must be a real, high-entropy value — never one of these.
_INSECURE_SECRET_MARKERS = (
    "change-me",
    "changeme",
    "insecure",
    "dev-secret",
    "dev-only",
)


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are read (in priority order) from real environment variables, then
    from the ``.env`` file, then from the defaults declared below.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # ignore unrelated env vars (PATH, etc.)
    )

    # ── Environment ──────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # ── Application ──────────────────────────────────────────────────────
    PROJECT_NAME: str = "InsightPulse API"
    API_V1_PREFIX: str = "/api/v1"

    # ── Database ─────────────────────────────────────────────────────────
    POSTGRES_USER: str = "insightpulse"
    POSTGRES_PASSWORD: str = "insightpulse"
    POSTGRES_DB: str = "insightpulse"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    # Optional full override, e.g. a managed production database URL.
    DATABASE_URL: str | None = None

    # ── JWT / security (consumed by Module 3 authentication) ─────────────
    JWT_SECRET_KEY: str = "dev-secret-change-me-please"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Rate limiting (auth endpoints) ───────────────────────────────────
    # Max requests per client IP within the window. Enforced in production
    # only (see app.core.rate_limit); set MAX <= 0 to disable entirely.
    AUTH_RATE_LIMIT_MAX: int = 10
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # ── AI content analysis (Module 7) ───────────────────────────────────
    # "auto"  -> OpenAI when OPENAI_API_KEY is set, else the mock provider
    # "mock"  -> always the deterministic offline provider
    # "openai"-> always OpenAI (requires OPENAI_API_KEY)
    AI_PROVIDER: str = "auto"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    # ── Social data providers ────────────────────────────────────────────
    # RealSocialProvider (production) fetches live data via a third-party vendor
    # for Instagram, TikTok, X and YouTube. MockSocialProvider is for local
    # development ONLY and must be enabled explicitly — it is NEVER used in
    # production (enforced by the validator below and by the registry).
    #   USE_MOCK_PROVIDER=true  -> deterministic mock (dev/local only)
    #   otherwise               -> real vendor-backed provider (credentials
    #                              required; missing creds raise a clear error)
    USE_MOCK_PROVIDER: bool = False
    # Which third-party vendor backs the real provider. The adapter is swappable
    # so switching vendors never touches business logic.  "apify" | "rapidapi"
    SOCIAL_DATA_VENDOR: str = "apify"
    # Vendor credentials (read from the environment only — never hardcode).
    APIFY_API_TOKEN: str | None = None
    RAPIDAPI_KEY: str | None = None
    # Resilience knobs for outbound vendor calls.
    SOCIAL_HTTP_TIMEOUT_SECONDS: int = 15
    SOCIAL_HTTP_MAX_RETRIES: int = 3

    # ── CORS ─────────────────────────────────────────────────────────────
    # NoDecode disables pydantic-settings' automatic JSON parsing so we can
    # accept a simple comma-separated string in the .env file.
    BACKEND_CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://localhost:5174",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def _assemble_cors_origins(cls, value: object) -> object:
        """Accept either a comma-separated string or a list of origins."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("SOCIAL_DATA_VENDOR")
    @classmethod
    def _validate_social_vendor(cls, value: str) -> str:
        allowed = {"apify", "rapidapi"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"SOCIAL_DATA_VENDOR must be one of {sorted(allowed)}")
        return normalized

    @model_validator(mode="after")
    def _validate_production_security(self) -> "Settings":
        """Fail fast on insecure production configuration.

        Development and tests keep permissive defaults untouched; these checks
        only bite when ``ENVIRONMENT=production`` so an unsafe deploy refuses to
        start instead of running with a forgeable token secret or wildcard CORS.
        """
        if self.ENVIRONMENT.lower() != "production":
            return self

        secret = self.JWT_SECRET_KEY
        lowered = secret.lower()
        if (
            secret == "dev-secret-change-me-please"
            or len(secret) < 32
            or any(marker in lowered for marker in _INSECURE_SECRET_MARKERS)
        ):
            raise ValueError(
                "JWT_SECRET_KEY must be a strong, unique value in production "
                "(>= 32 chars, not a development placeholder)."
            )

        if "*" in self.BACKEND_CORS_ORIGINS:
            raise ValueError(
                "BACKEND_CORS_ORIGINS must list explicit origins in production; "
                "'*' is unsafe with credentialed requests."
            )

        if self.USE_MOCK_PROVIDER:
            raise ValueError(
                "USE_MOCK_PROVIDER must be false in production — the mock "
                "provider returns synthetic data and is for local development "
                "only. Configure real vendor credentials instead."
            )
        return self

    @property
    def sqlalchemy_database_uri(self) -> str:
        """Build the SQLAlchemy connection URL (psycopg 3 driver)."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (environment is read only once)."""
    return Settings()


# Convenience singleton for direct imports: ``from app.core.config import settings``
settings = get_settings()
