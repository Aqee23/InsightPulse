"""Shared FastAPI dependencies (the composition root for the API layer).

This is where abstract ports are wired to concrete implementations and where the
authenticated user is resolved from a request. Keeping the wiring here means
routers stay thin and the rest of the app depends only on interfaces.
"""

from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.interfaces.refresh_token_repository import RefreshTokenRepository
from app.application.interfaces.user_repository import UserRepository
from app.application.services.analysis_service import AnalysisService
from app.application.services.auth_service import AuthService
from app.application.services.benchmark_service import BenchmarkService
from app.application.services.competitor_service import CompetitorService
from app.application.services.dashboard_service import DashboardService
from app.application.services.hook_service import HookService
from app.application.services.post_service import PostService
from app.application.services.recommendation_service import RecommendationService
from app.application.services.social_account_service import SocialAccountService
from app.application.services.strategy_service import StrategyService
from app.application.services.sync_service import SyncService
from app.application.services.token_service import TokenService
from app.core.tokens import ACCESS_TOKEN_TYPE, TokenError, decode_token
from app.domain.entities.role import Role
from app.domain.entities.user import User
from app.infrastructure.database import get_db
from app.infrastructure.repositories.ai_analysis_repository import (
    SqlAlchemyAIAnalysisRepository,
)
from app.infrastructure.repositories.benchmark_repository import (
    SqlAlchemyBenchmarkRepository,
)
from app.infrastructure.repositories.competitor_repository import (
    SqlAlchemyCompetitorRepository,
)
from app.infrastructure.repositories.hook_repository import (
    SqlAlchemyHookRepository,
)
from app.infrastructure.repositories.strategy_repository import (
    SqlAlchemyStrategyRepository,
)
from app.infrastructure.repositories.post_repository import (
    SqlAlchemyPostRepository,
)
from app.infrastructure.repositories.recommendation_repository import (
    SqlAlchemyRecommendationRepository,
)
from app.infrastructure.repositories.refresh_token_repository import (
    SqlAlchemyRefreshTokenRepository,
)
from app.infrastructure.repositories.social_account_repository import (
    SqlAlchemySocialAccountRepository,
)
from app.infrastructure.repositories.user_repository import SqlAlchemyUserRepository

# HTTPBearer reads "Authorization: Bearer <token>" and adds the Authorize button
# in Swagger. auto_error=False lets us return a consistent 401 for a missing
# token (HTTPBearer's built-in default would be 403).
_bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    """Provide the concrete user repository, bound to the request's DB session."""
    return SqlAlchemyUserRepository(db)


def get_refresh_token_repository(
    db: Session = Depends(get_db),
) -> RefreshTokenRepository:
    """Provide the concrete refresh-token repository."""
    return SqlAlchemyRefreshTokenRepository(db)


def get_auth_service(
    users: UserRepository = Depends(get_user_repository),
) -> AuthService:
    """Build an AuthService backed by the user repository."""
    return AuthService(users)


def get_token_service(
    users: UserRepository = Depends(get_user_repository),
    refresh_tokens: RefreshTokenRepository = Depends(get_refresh_token_repository),
) -> TokenService:
    """Build a TokenService for issuing/rotating/revoking tokens."""
    return TokenService(users, refresh_tokens)


def get_competitor_service(
    db: Session = Depends(get_db),
) -> CompetitorService:
    """Build a CompetitorService backed by the SQLAlchemy competitor repository."""
    return CompetitorService(SqlAlchemyCompetitorRepository(db))


def get_social_account_service(
    db: Session = Depends(get_db),
) -> SocialAccountService:
    """Build a SocialAccountService.

    Ownership checks are delegated to a CompetitorService sharing the same DB
    session, so an account can only be touched by the owner of its competitor.
    """
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    return SocialAccountService(
        SqlAlchemySocialAccountRepository(db), competitor_service
    )


def get_sync_service(db: Session = Depends(get_db)) -> SyncService:
    """Build a SyncService: providers + account/post repos + ownership.

    Ownership is delegated to a CompetitorService on the same DB session.
    """
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    return SyncService(
        accounts=SqlAlchemySocialAccountRepository(db),
        posts=SqlAlchemyPostRepository(db),
        competitors=competitor_service,
    )


def get_post_service(db: Session = Depends(get_db)) -> PostService:
    """Build a PostService for reading collected posts (owner-scoped)."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    account_service = SocialAccountService(
        SqlAlchemySocialAccountRepository(db), competitor_service
    )
    return PostService(
        SqlAlchemyPostRepository(db), competitor_service, account_service
    )


def get_analysis_service(db: Session = Depends(get_db)) -> AnalysisService:
    """Build an AnalysisService (AI analysis pipeline), owner-scoped."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    return AnalysisService(
        analyses=SqlAlchemyAIAnalysisRepository(db),
        posts=SqlAlchemyPostRepository(db),
        competitors=competitor_service,
    )


def get_benchmark_service(db: Session = Depends(get_db)) -> BenchmarkService:
    """Build a BenchmarkService (read-only aggregation over stored data)."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    return BenchmarkService(SqlAlchemyBenchmarkRepository(db), competitor_service)


def get_recommendation_service(
    db: Session = Depends(get_db),
) -> RecommendationService:
    """Build a RecommendationService (reuses benchmark data, no new AI)."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    benchmark_service = BenchmarkService(
        SqlAlchemyBenchmarkRepository(db), competitor_service
    )
    return RecommendationService(
        SqlAlchemyRecommendationRepository(db),
        benchmark_service,
        competitor_service,
    )


def get_strategy_service(db: Session = Depends(get_db)) -> StrategyService:
    """Build a StrategyService (reuses benchmark + recommendation + hook data)."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    benchmark_service = BenchmarkService(
        SqlAlchemyBenchmarkRepository(db), competitor_service
    )
    recommendation_service = RecommendationService(
        SqlAlchemyRecommendationRepository(db),
        benchmark_service,
        competitor_service,
    )
    hook_service = HookService(
        SqlAlchemyHookRepository(db),
        benchmark_service,
        recommendation_service,
        competitor_service,
    )
    return StrategyService(
        SqlAlchemyStrategyRepository(db),
        benchmark_service,
        recommendation_service,
        hook_service,
        competitor_service,
    )


def get_hook_service(db: Session = Depends(get_db)) -> HookService:
    """Build a HookService (reuses benchmark + recommendation data, no new AI)."""
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    benchmark_service = BenchmarkService(
        SqlAlchemyBenchmarkRepository(db), competitor_service
    )
    recommendation_service = RecommendationService(
        SqlAlchemyRecommendationRepository(db),
        benchmark_service,
        competitor_service,
    )
    return HookService(
        SqlAlchemyHookRepository(db),
        benchmark_service,
        recommendation_service,
        competitor_service,
    )


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    """Build a DashboardService from existing repositories/services.

    It reads the benchmark aggregates directly from the repository (one pass —
    see DashboardService) and reuses the Recommendation and Social-account
    services, all bound to the same request DB session.
    """
    competitor_service = CompetitorService(SqlAlchemyCompetitorRepository(db))
    benchmark_service = BenchmarkService(
        SqlAlchemyBenchmarkRepository(db), competitor_service
    )
    recommendation_service = RecommendationService(
        SqlAlchemyRecommendationRepository(db),
        benchmark_service,
        competitor_service,
    )
    account_service = SocialAccountService(
        SqlAlchemySocialAccountRepository(db), competitor_service
    )
    return DashboardService(
        SqlAlchemyBenchmarkRepository(db),
        recommendation_service,
        account_service,
        SqlAlchemyHookRepository(db),
        SqlAlchemyStrategyRepository(db),
        SqlAlchemyAIAnalysisRepository(db),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    users: UserRepository = Depends(get_user_repository),
) -> User:
    """Resolve the authenticated user from the Bearer access token.

    Raises 401 for a missing/invalid/expired token, a non-access token type, or
    a user that no longer exists or has been deactivated.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or not credentials.credentials:
        raise credentials_error

    try:
        claims = decode_token(credentials.credentials)
    except TokenError:
        # Covers bad signature, expired token, malformed token, etc.
        raise credentials_error

    # A refresh token must never unlock a protected route.
    if claims.get("type") != ACCESS_TOKEN_TYPE:
        raise credentials_error

    try:
        user_id = int(claims.get("sub"))
    except (TypeError, ValueError):
        raise credentials_error

    user = users.get_by_id(user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return user


def require_role(*allowed_roles: Role) -> Callable[..., User]:
    """Build a dependency that only allows users with one of ``allowed_roles``.

    Layered on get_current_user: authentication (401) is checked first, then
    this authorization check (403). The role is read from the freshly-loaded
    user, so role changes take effect immediately. Returns the user so the
    handler can use it too.
    """

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return user

    return dependency


# Convenience dependency for admin-only routes: Depends(get_current_admin).
get_current_admin = require_role(Role.ADMIN)
