"""Competitor management use cases.

Enforces ownership, duplicate prevention, and website normalization. Depends
only on the repository port and domain objects — no framework or DB code.
"""

from typing import Any
from urllib.parse import urlsplit, urlunsplit

from app.application.interfaces.competitor_repository import CompetitorRepository
from app.domain.entities.competitor import Competitor
from app.domain.entities.user import User
from app.domain.exceptions import CompetitorNotFoundError, DuplicateCompetitorError

# Fields a client is allowed to change via an update.
_UPDATABLE_FIELDS = (
    "company_name",
    "website",
    "industry",
    "description",
    "logo_url",
    "country",
    "notes",
    "is_active",
)


class CompetitorService:
    def __init__(self, competitors: CompetitorRepository) -> None:
        self._competitors = competitors

    def create(
        self,
        *,
        owner: User,
        company_name: str,
        website: str,
        industry: str,
        description: str | None = None,
        logo_url: str | None = None,
        country: str | None = None,
        notes: str | None = None,
    ) -> Competitor:
        """Create a competitor for the owner, rejecting duplicate websites."""
        normalized_website = self._normalize_website(website)

        if (
            self._competitors.get_by_user_and_website(owner.id, normalized_website)
            is not None
        ):
            raise DuplicateCompetitorError(normalized_website)

        competitor = Competitor(
            user_id=owner.id,
            company_name=company_name.strip(),
            website=normalized_website,
            industry=industry,
            description=description,
            logo_url=logo_url,
            country=country,
            notes=notes,
        )
        return self._competitors.add(competitor)

    def list_for(self, requester: User) -> list[Competitor]:
        """List competitors: only the requester's own, or all for an admin."""
        if requester.is_admin:
            return self._competitors.list_all()
        return self._competitors.list_by_user(requester.id)

    def get_for(self, requester: User, competitor_id: int) -> Competitor:
        """Fetch a competitor the requester is allowed to access, else 404."""
        competitor = self._competitors.get_by_id(competitor_id)
        if competitor is None or not self._can_access(requester, competitor):
            # Hide existence of competitors the requester does not own.
            raise CompetitorNotFoundError()
        return competitor

    def update_for(
        self, requester: User, competitor_id: int, changes: dict[str, Any]
    ) -> Competitor:
        """Apply a partial update to a competitor the requester owns."""
        competitor = self.get_for(requester, competitor_id)  # ownership check

        for field in _UPDATABLE_FIELDS:
            if field not in changes:
                continue
            value = changes[field]
            if field == "website" and value is not None:
                value = self._normalize_website(value)
            elif field == "company_name" and value is not None:
                value = value.strip()
            setattr(competitor, field, value)

        return self._competitors.update(competitor)

    def delete_for(self, requester: User, competitor_id: int) -> None:
        """Delete a competitor the requester owns."""
        competitor = self.get_for(requester, competitor_id)  # ownership check
        self._competitors.delete(competitor.id)

    def list_competitors(
        self,
        requester: User,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        industry: str | None = None,
        is_active: bool | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Competitor], int]:
        """Return a page of competitors + total (own; all for admins)."""
        owner_id = None if requester.is_admin else requester.id
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        return self._competitors.list_paginated(
            owner_id=owner_id,
            page=page,
            page_size=page_size,
            search=search,
            industry=industry,
            is_active=is_active,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def search_competitors(
        self, requester: User, *, query: str, page: int = 1, page_size: int = 20
    ) -> tuple[list[Competitor], int]:
        """Search competitors by company name / industry (owner-scoped)."""
        return self.list_competitors(
            requester, page=page, page_size=page_size, search=query
        )

    def industries(self, requester: User) -> list[str]:
        """Return the distinct industries available to the requester."""
        owner_id = None if requester.is_admin else requester.id
        return self._competitors.distinct_industries(owner_id)

    def set_status(
        self, requester: User, competitor_id: int, *, is_active: bool
    ) -> Competitor:
        """Activate / deactivate a competitor the requester owns."""
        competitor = self.get_for(requester, competitor_id)  # ownership check
        competitor.is_active = is_active
        return self._competitors.update(competitor)

    @staticmethod
    def _can_access(requester: User, competitor: Competitor) -> bool:
        return requester.is_admin or competitor.user_id == requester.id

    @staticmethod
    def _normalize_website(website: str) -> str:
        """Lowercase scheme+host and strip a trailing slash for consistent keys."""
        parts = urlsplit(website.strip())
        return urlunsplit(
            (
                parts.scheme.lower(),
                parts.netloc.lower(),
                parts.path.rstrip("/"),
                parts.query,
                parts.fragment,
            )
        )
