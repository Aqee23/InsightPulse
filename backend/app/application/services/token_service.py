"""Token lifecycle use cases: issue, rotate, and revoke refresh tokens.

Owns the stateful side of authentication tokens (persistence + rotation),
depending only on repository ports and the core token utilities.
"""

from dataclasses import dataclass
from datetime import datetime, timezone

from app.application.interfaces.refresh_token_repository import RefreshTokenRepository
from app.application.interfaces.user_repository import UserRepository
from app.core.tokens import (
    REFRESH_TOKEN_TYPE,
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
)
from app.domain.entities.refresh_token import RefreshToken
from app.domain.entities.user import User
from app.domain.exceptions import InvalidRefreshTokenError


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str


class TokenService:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
    ) -> None:
        self._users = users
        self._refresh = refresh_tokens

    def issue_tokens(self, user: User) -> TokenPair:
        """Create an access token and a fresh, persisted refresh token."""
        access_token = create_access_token(
            subject=str(user.id), role=user.role.value
        )
        refresh_token = self._issue_refresh_token(user.id)
        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    def rotate(self, refresh_token: str) -> TokenPair:
        """Validate a refresh token and issue a new pair (single-use rotation).

        Raises InvalidRefreshTokenError for an invalid/unknown/expired token,
        and revokes the whole token family if a revoked token is reused.
        """
        try:
            claims = decode_token(refresh_token)
        except TokenError as exc:
            raise InvalidRefreshTokenError() from exc

        if claims.get("type") != REFRESH_TOKEN_TYPE:
            raise InvalidRefreshTokenError()

        record = self._refresh.get_by_hash(hash_token(refresh_token))
        if record is None:
            raise InvalidRefreshTokenError()

        if record.revoked:
            # A revoked token being reused signals theft: burn the whole family.
            self._refresh.revoke_all_for_user(record.user_id)
            raise InvalidRefreshTokenError()

        # Valid: revoke this token and issue a brand-new pair.
        self._refresh.revoke(record.id)

        user = self._users.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise InvalidRefreshTokenError()

        access_token = create_access_token(
            subject=str(user.id), role=user.role.value
        )
        new_refresh_token = self._issue_refresh_token(user.id)
        return TokenPair(access_token=access_token, refresh_token=new_refresh_token)

    def revoke(self, refresh_token: str) -> None:
        """Revoke a refresh token if it exists (used by logout, Step 11)."""
        try:
            record = self._refresh.get_by_hash(hash_token(refresh_token))
        except Exception:
            record = None
        if record is not None and not record.revoked:
            self._refresh.revoke(record.id)

    def _issue_refresh_token(self, user_id: int) -> str:
        """Create a refresh JWT and persist its hash for rotation/revocation."""
        token = create_refresh_token(subject=str(user_id))
        claims = decode_token(token)
        self._refresh.add(
            RefreshToken(
                user_id=user_id,
                jti=claims["jti"],
                token_hash=hash_token(token),
                expires_at=datetime.fromtimestamp(claims["exp"], tz=timezone.utc),
            )
        )
        return token
