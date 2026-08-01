"""Repository port for social-account persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.social_account import SocialAccount


@dataclass
class SocialAccountWithContext:
    """A social account plus its competitor's name, for cross-competitor lists."""

    account: SocialAccount
    competitor_name: str


class SocialAccountRepository(ABC):
    @abstractmethod
    def add(self, account: SocialAccount) -> SocialAccount:
        """Persist a new social account."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, account_id: int) -> SocialAccount | None:
        """Return the account with this id, or None."""
        raise NotImplementedError

    @abstractmethod
    def list_by_competitor(self, competitor_id: int) -> list[SocialAccount]:
        """Return all accounts for a competitor (newest first)."""
        raise NotImplementedError

    @abstractmethod
    def update(self, account: SocialAccount) -> SocialAccount:
        """Persist changes to an existing account."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, account_id: int) -> None:
        """Delete an account by id."""
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(self, owner_id: int) -> list[SocialAccountWithContext]:
        """Return all accounts under the owner's competitors (newest first)."""
        raise NotImplementedError

    @abstractmethod
    def list_needing_sync(
        self, older_than: datetime, limit: int = 100
    ) -> list[SocialAccount]:
        """Return active accounts never synced or last synced before a cutoff.

        This is the seam an auto-sync scheduler would call; it is deliberately
        not user-scoped (a background job acts system-wide).
        """
        raise NotImplementedError
