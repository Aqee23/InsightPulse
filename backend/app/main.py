"""FastAPI application entrypoint.

Builds the application via a factory (`create_app`) so it can be constructed
fresh in tests. Wires logging, CORS, and routers. Run with:

    uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.errors import register_exception_handlers
from app.api.health import router as health_router
from app.api.v1.router import api_router as api_v1_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger

_DESCRIPTION = """
InsightPulse — social media competitive-intelligence API.

## Authentication flow
1. **Register** — `POST /api/v1/auth/register`
2. **Login** — `POST /api/v1/auth/login` → returns an **access token** (short-lived)
   and a **refresh token** (long-lived).
3. Call **protected** endpoints with `Authorization: Bearer <access_token>` —
   use the **Authorize** button above and paste the access token.
4. **Refresh** — `POST /api/v1/auth/refresh` rotates the refresh token when the
   access token expires.
5. **Logout** — `POST /api/v1/auth/logout` revokes the refresh token.

## Competitor & social data model
`User → Competitor → SocialAccount → Post`. You own competitors; social accounts
belong to a competitor; posts are collected per account. Access is enforced
through the competitor, so accounts/posts under a competitor you don't own return
**404** (their existence is never revealed).

## Collecting posts
Connect an account (`POST /api/v1/social-accounts`), then **sync**
(`POST /api/v1/social-accounts/{id}/sync`) to fetch its public profile + recent
posts. Sync refreshes the account's metrics and `last_sync`, and stores posts with
**deduplication** — re-syncing never creates duplicate posts. Read them back via
the paginated `GET /api/v1/social-accounts/{id}/posts`.

## AI content analysis
Run structured AI analysis over a collected post
(`POST /api/v1/analysis/run/{post_id}`) — sentiment, tone, content type,
keywords, hashtags, CTA, engagement estimate, summary and a confidence score are
stored one-to-one with the post. One analysis per post: re-running returns 409
unless `?force=true` (refresh). Batch a competitor with
`POST /api/v1/analysis/run-all/{competitor_id}`, read one with
`GET /api/v1/analysis/{post_id}`, or list them via `GET /api/v1/analysis/history`.
The provider is swappable (mock by default; OpenAI when configured).

## Competitor benchmarking
Compare competitors from already-stored data (no new AI): `GET /api/v1/benchmark/overview`
(headline numbers), `GET /api/v1/benchmark/competitors` (per-competitor metrics,
ranked), `GET /api/v1/benchmark/rankings?by=…`, `GET /api/v1/benchmark/competitor/{id}`,
and `GET /api/v1/benchmark/trends` (weekly). All accept the same filters
(`competitor_ids`, `platform`, `date_from`/`date_to`, `content_type`, `sentiment`).

All errors share a consistent shape:
`{"error": {"code": "...", "message": "...", "details": null}}`.
"""

_TAGS_METADATA = [
    {
        "name": "auth",
        "description": "Registration, login, token refresh/rotation, logout, "
        "and the current-user profile.",
    },
    {
        "name": "competitors",
        "description": "Manage the competitors you track (CRUD, search, filter).",
    },
    {
        "name": "social-accounts",
        "description": "Connect competitors' social accounts, sync their public "
        "posts (with deduplication), and read collected posts.",
    },
    {
        "name": "posts",
        "description": "Browse collected posts across your competitors' accounts, "
        "and view a single post.",
    },
    {
        "name": "analysis",
        "description": "Run structured AI content analysis on collected posts "
        "(sentiment, tone, keywords, CTA, engagement, summary) and read the "
        "stored insights.",
    },
    {
        "name": "benchmark",
        "description": "Compare competitors from stored posts + analysis "
        "(rankings, aggregates, trends). Read-only, no AI.",
    },
    {"name": "health", "description": "Service and database liveness checks."},
    {"name": "root", "description": "Basic service metadata."},
]


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    configure_logging()
    log = get_logger(__name__)

    # Interactive docs + schema are disabled in production so the full API
    # surface isn't published to the public internet. Enabled everywhere else.
    docs_enabled = not settings.is_production

    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=__version__,
        summary="Social media competitive-intelligence API for InsightPulse.",
        description=_DESCRIPTION,
        openapi_tags=_TAGS_METADATA,
        contact={"name": "InsightPulse Team"},
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    # Cross-Origin Resource Sharing: allow the configured frontend origins.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Operational health check (unversioned, root-level).
    app.include_router(health_router)

    # Versioned API — auth and business routers mount under this prefix.
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    # Consistent error-response shape across the whole API.
    register_exception_handlers(app)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        """Basic service metadata + link to the interactive docs."""
        return {
            "name": settings.PROJECT_NAME,
            "version": __version__,
            "docs": "/docs",
        }

    log.info(
        "%s v%s ready (env=%s)",
        settings.PROJECT_NAME,
        __version__,
        settings.ENVIRONMENT,
    )
    return app


app = create_app()
