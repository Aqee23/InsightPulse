"""Repository port for refresh-token persistence."""

from abc import ABC, abstractmethod

from app.domain.entities.refresh_token import RefreshToken


class RefreshTokenRepository(ABC):
    """Abstract persistence operations for refresh tokens."""

    @abstractmethod
    def add(self, token: RefreshToken) -> RefreshToken:
        """Persist a new refresh-token record."""
        raise NotImplementedError

    @abstractmethod
    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Return the record for this token hash, or None."""
        raise NotImplementedError

    @abstractmethod
    def revoke(self, token_id: int) -> None:
        """Mark a single refresh token as revoked."""
        raise NotImplementedError

    @abstractmethod
    def revoke_all_for_user(self, user_id: int) -> None:
        """Revoke every refresh token belonging to a user (theft response)."""
        raise NotImplementedError
