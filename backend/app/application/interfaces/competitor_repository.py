"""Repository port (interface) for competitor persistence."""

from abc import ABC, abstractmethod

from app.domain.entities.competitor import Competitor


class CompetitorRepository(ABC):
    """Abstract CRUD operations for competitors."""

    @abstractmethod
    def add(self, competitor: Competitor) -> Competitor:
        """Persist a new competitor and return it with id/timestamps populated."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, competitor_id: int) -> Competitor | None:
        """Return the competitor with this id, or None."""
        raise NotImplementedError

    @abstractmethod
    def get_by_user_and_website(
        self, user_id: int, website: str
    ) -> Competitor | None:
        """Return a user's competitor matching this website (duplicate check)."""
        raise NotImplementedError

    @abstractmethod
    def list_by_user(self, user_id: int) -> list[Competitor]:
        """Return all competitors owned by a user (newest first)."""
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> list[Competitor]:
        """Return every competitor (admin scope, newest first)."""
        raise NotImplementedError

    @abstractmethod
    def update(self, competitor: Competitor) -> Competitor:
        """Persist changes to an existing competitor and return it."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, competitor_id: int) -> None:
        """Delete a competitor by id."""
        raise NotImplementedError

    @abstractmethod
    def list_paginated(
        self,
        *,
        owner_id: int | None,
        page: int,
        page_size: int,
        search: str | None = None,
        industry: str | None = None,
        is_active: bool | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Competitor], int]:
        """Return a page of competitors plus the total count.

        Supports search (company name / industry), filters (industry,
        active/inactive), sorting, and pagination. ``owner_id=None`` returns
        competitors across all users (admin scope).
        """
        raise NotImplementedError

    @abstractmethod
    def distinct_industries(self, owner_id: int | None) -> list[str]:
        """Return the distinct industries present (for filter dropdowns)."""
        raise NotImplementedError
