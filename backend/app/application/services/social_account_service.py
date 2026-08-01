"""Social-account use cases.

Ownership is enforced through the competitor: every operation first checks the
requester owns the account's competitor (via CompetitorService.get_for), so a
non-owner gets a 404 that hides the account's existence.
"""

from typing import Any
from urllib.parse import urlsplit, urlunsplit

from app.application.interfaces.social_account_repository import (
    SocialAccountRepository,
    SocialAccountWithContext,
)
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.platform import (
    Platform,
    allowed_domains,
    platform_host_ok,
)
from app.domain.entities.social_account import SocialAccount
from app.domain.entities.user import User
from app.domain.exceptions import (
    CompetitorNotFoundError,
    InvalidProfileUrlError,
    SocialAccountNotFoundError,
)

_UPDATABLE_FIELDS = ("username", "profile_url", "profile_image", "is_active")


def _normalize_url(url: str) -> str:
    """Lowercase the host and drop a trailing slash for consistent storage."""
    parts = urlsplit(url.strip())
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            parts.query,
            parts.fragment,
        )
    )


class SocialAccountService:
    def __init__(
        self,
        accounts: SocialAccountRepository,
        competitors: CompetitorService,
    ) -> None:
        self._accounts = accounts
        self._competitors = competitors

    def create(
        self,
        requester: User,
        *,
        competitor_id: int,
        platform: Platform,
        username: str,
        profile_url: str,
        profile_image: str | None = None,
    ) -> SocialAccount:
        # Raises CompetitorNotFoundError (404) if the requester doesn't own it.
        self._competitors.get_for(requester, competitor_id)
        account = SocialAccount(
            competitor_id=competitor_id,
            platform=platform,
            username=username.strip(),
            profile_url=_normalize_url(profile_url),
            profile_image=profile_image,
        )
        return self._accounts.add(account)

    def list_for(
        self, requester: User, competitor_id: int
    ) -> list[SocialAccountWithContext]:
        # get_for returns the competitor (and enforces ownership), so we get its
        # name for free without a second query.
        competitor = self._competitors.get_for(requester, competitor_id)
        accounts = self._accounts.list_by_competitor(competitor_id)
        return [
            SocialAccountWithContext(a, competitor.company_name) for a in accounts
        ]

    def list_all_for_owner(
        self, requester: User
    ) -> list[SocialAccountWithContext]:
        """Every account under the requester's competitors, across competitors."""
        return self._accounts.list_for_owner(requester.id)

    def get_for(self, requester: User, account_id: int) -> SocialAccount:
        account = self._accounts.get_by_id(account_id)
        if account is None:
            raise SocialAccountNotFoundError()
        try:
            self._competitors.get_for(requester, account.competitor_id)
        except CompetitorNotFoundError:
            # Hide existence of accounts under competitors the user can't access.
            raise SocialAccountNotFoundError() from None
        return account

    def update_for(
        self, requester: User, account_id: int, changes: dict[str, Any]
    ) -> SocialAccount:
        account = self.get_for(requester, account_id)  # ownership check
        for field in _UPDATABLE_FIELDS:
            if field not in changes:
                continue
            value = changes[field]
            if field == "username" and value is not None:
                value = value.strip()
            elif field == "profile_url" and value is not None:
                # Platform is immutable, so validate the new URL against it here
                # (the update schema has no platform to check against).
                if not platform_host_ok(account.platform, value):
                    raise InvalidProfileUrlError(
                        f"{account.platform.value} profile URL must be on: "
                        f"{allowed_domains(account.platform)}"
                    )
                value = _normalize_url(value)
            setattr(account, field, value)
        return self._accounts.update(account)

    def delete_for(self, requester: User, account_id: int) -> None:
        account = self.get_for(requester, account_id)  # ownership check
        self._accounts.delete(account.id)
