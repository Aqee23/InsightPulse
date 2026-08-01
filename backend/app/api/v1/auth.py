"""Authentication endpoints (v1).

Routers stay thin: they call services and return responses. Domain errors
raised by the services (EmailAlreadyExistsError, InvalidCredentialsError,
InvalidRefreshTokenError) are translated to HTTP status codes by the global
exception handlers in app.api.errors.
"""

from fastapi import APIRouter, Depends, status

from app.api.deps import get_auth_service, get_current_user, get_token_service
from app.api.v1.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from app.api.v1.schemas.user import UserCreate, UserResponse
from app.application.services.auth_service import AuthService
from app.application.services.token_service import TokenService
from app.core.rate_limit import rate_limit_auth
from app.domain.entities.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    dependencies=[Depends(rate_limit_auth)],
)
def register(
    payload: UserCreate,
    service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """Create a new user account and return the safe user representation.

    A duplicate email raises EmailAlreadyExistsError -> 409 (global handler).
    """
    user = service.register(
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
    )
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and obtain access + refresh tokens",
    dependencies=[Depends(rate_limit_auth)],
)
def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
    token_service: TokenService = Depends(get_token_service),
) -> TokenResponse:
    """Verify credentials and return a new access + refresh token pair.

    Bad credentials raise InvalidCredentialsError -> 401 (global handler).
    """
    user = auth_service.authenticate(email=payload.email, password=payload.password)
    tokens = token_service.issue_tokens(user)
    return TokenResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Exchange a refresh token for a new token pair (rotation)",
    dependencies=[Depends(rate_limit_auth)],
)
def refresh(
    payload: RefreshRequest,
    token_service: TokenService = Depends(get_token_service),
) -> TokenResponse:
    """Rotate the refresh token.

    An invalid/expired/reused token raises InvalidRefreshTokenError -> 401.
    """
    tokens = token_service.rotate(payload.refresh_token)
    return TokenResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Log out by revoking the given refresh token",
)
def logout(
    payload: RefreshRequest,
    token_service: TokenService = Depends(get_token_service),
) -> dict[str, str]:
    """Revoke the supplied refresh token.

    Idempotent and always succeeds — an unknown or already-revoked token is a
    no-op, so this never reveals whether a token was valid. The client must
    also discard its (short-lived) access token.
    """
    token_service.revoke(payload.refresh_token)
    return {"detail": "Successfully logged out"}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the current authenticated user's profile",
)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the profile of the user identified by the access token.

    Protected: requires a valid Bearer access token. Never exposes the
    password hash (UserResponse omits it).
    """
    return UserResponse.model_validate(current_user)
