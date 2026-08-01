"""Global exception handlers producing a single, consistent error shape.

Every error response has the form::

    {"error": {"code": "<machine_code>", "message": "<human message>",
               "details": <optional list or null>}}

Domain exceptions are mapped to HTTP status codes here, so routers can simply
call the services and let a raised domain error become the right response.
"""

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger
from app.domain.exceptions import (
    AnalysisAlreadyExistsError,
    AnalysisFailedError,
    AnalysisNotFoundError,
    CompetitorNotFoundError,
    HookNotFoundError,
    StrategyNotFoundError,
    DuplicateCompetitorError,
    DuplicateSocialAccountError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidProfileUrlError,
    InvalidRefreshTokenError,
    PostNotFoundError,
    ProviderAuthError,
    ProviderDataError,
    ProviderError,
    ProviderNotConfiguredError,
    ProviderRateLimitedError,
    ProviderUnavailableError,
    RecommendationNotFoundError,
    SocialAccountNotFoundError,
)

log = get_logger(__name__)

_STATUS_CODE_NAMES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    429: "too_many_requests",
    500: "internal_error",
    502: "bad_gateway",
    503: "service_unavailable",
}


def _error_response(
    status_code: int, code: str, message: str, details: Any = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all global exception handlers to the FastAPI app."""

    @app.exception_handler(EmailAlreadyExistsError)
    async def _email_exists(request: Request, exc: EmailAlreadyExistsError):
        return _error_response(
            status.HTTP_409_CONFLICT,
            "email_already_exists",
            "Email already registered",
        )

    @app.exception_handler(InvalidCredentialsError)
    async def _invalid_credentials(request: Request, exc: InvalidCredentialsError):
        return _error_response(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Invalid email or password",
        )

    @app.exception_handler(InvalidRefreshTokenError)
    async def _invalid_refresh(request: Request, exc: InvalidRefreshTokenError):
        return _error_response(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_refresh_token",
            "Invalid or expired refresh token",
        )

    @app.exception_handler(DuplicateCompetitorError)
    async def _duplicate_competitor(request: Request, exc: DuplicateCompetitorError):
        return _error_response(
            status.HTTP_409_CONFLICT,
            "duplicate_competitor",
            "A competitor with this website already exists",
        )

    @app.exception_handler(CompetitorNotFoundError)
    async def _competitor_not_found(request: Request, exc: CompetitorNotFoundError):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "competitor_not_found",
            "Competitor not found",
        )

    @app.exception_handler(DuplicateSocialAccountError)
    async def _duplicate_social_account(
        request: Request, exc: DuplicateSocialAccountError
    ):
        return _error_response(
            status.HTTP_409_CONFLICT,
            "duplicate_social_account",
            str(exc),
        )

    @app.exception_handler(SocialAccountNotFoundError)
    async def _social_account_not_found(
        request: Request, exc: SocialAccountNotFoundError
    ):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "social_account_not_found",
            "Social account not found",
        )

    @app.exception_handler(InvalidProfileUrlError)
    async def _invalid_profile_url(request: Request, exc: InvalidProfileUrlError):
        return _error_response(
            422,  # Unprocessable Content
            "invalid_profile_url",
            str(exc),
        )

    @app.exception_handler(PostNotFoundError)
    async def _post_not_found(request: Request, exc: PostNotFoundError):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "post_not_found",
            "Post not found",
        )

    @app.exception_handler(AnalysisNotFoundError)
    async def _analysis_not_found(request: Request, exc: AnalysisNotFoundError):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "analysis_not_found",
            "Analysis not found",
        )

    @app.exception_handler(AnalysisAlreadyExistsError)
    async def _analysis_exists(request: Request, exc: AnalysisAlreadyExistsError):
        return _error_response(
            status.HTTP_409_CONFLICT,
            "analysis_already_exists",
            "Analysis already exists for this post (use force to refresh)",
        )

    @app.exception_handler(AnalysisFailedError)
    async def _analysis_failed(request: Request, exc: AnalysisFailedError):
        return _error_response(
            status.HTTP_502_BAD_GATEWAY,
            "ai_analysis_failed",
            "AI analysis failed",
        )

    @app.exception_handler(RecommendationNotFoundError)
    async def _recommendation_not_found(
        request: Request, exc: RecommendationNotFoundError
    ):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "recommendation_not_found",
            "Recommendation not found",
        )

    @app.exception_handler(HookNotFoundError)
    async def _hook_not_found(request: Request, exc: HookNotFoundError):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "hook_not_found",
            "Hook not found",
        )

    @app.exception_handler(StrategyNotFoundError)
    async def _strategy_not_found(request: Request, exc: StrategyNotFoundError):
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "strategy_not_found",
            "Strategy not found",
        )

    # ── Social data provider failures ──
    @app.exception_handler(ProviderRateLimitedError)
    async def _provider_rate_limited(request: Request, exc: ProviderRateLimitedError):
        return _error_response(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "provider_rate_limited",
            "The data provider is rate-limiting requests. Please retry shortly.",
        )

    @app.exception_handler(ProviderAuthError)
    async def _provider_auth(request: Request, exc: ProviderAuthError):
        # 502: the upstream vendor rejected OUR credentials — a server-side issue.
        return _error_response(
            status.HTTP_502_BAD_GATEWAY,
            "provider_auth_error",
            "The data provider rejected the request credentials.",
        )

    @app.exception_handler(ProviderDataError)
    async def _provider_data(request: Request, exc: ProviderDataError):
        return _error_response(
            status.HTTP_502_BAD_GATEWAY,
            "provider_data_error",
            "The data provider returned an unexpected response.",
        )

    @app.exception_handler(ProviderNotConfiguredError)
    async def _provider_not_configured(
        request: Request, exc: ProviderNotConfiguredError
    ):
        return _error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "provider_not_configured",
            "Live data collection is not configured.",
        )

    @app.exception_handler(ProviderUnavailableError)
    async def _provider_unavailable(request: Request, exc: ProviderUnavailableError):
        return _error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "provider_unavailable",
            "The data provider is temporarily unavailable. Please retry shortly.",
        )

    # Base handler catches any ProviderError subtype not matched above.
    @app.exception_handler(ProviderError)
    async def _provider_error(request: Request, exc: ProviderError):
        return _error_response(
            status.HTTP_502_BAD_GATEWAY,
            "provider_error",
            "The data provider request failed.",
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        details = [
            {
                "field": ".".join(
                    str(part) for part in err["loc"] if part != "body"
                ),
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
        return _error_response(
            422,  # Unprocessable Content
            "validation_error",
            "Validation failed",
            details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_exc(request: Request, exc: StarletteHTTPException):
        code = _STATUS_CODE_NAMES.get(exc.status_code, "error")
        message = exc.detail if isinstance(exc.detail, str) else code
        return _error_response(exc.status_code, code, message)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        # Log the real error; return a generic message so internals never leak.
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            "An unexpected error occurred",
        )
