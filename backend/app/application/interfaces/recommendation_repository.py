"""Repository port for recommendation persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities.priority import Priority
from app.domain.entities.recommendation import Recommendation
from app.domain.entities.recommendation_category import RecommendationCategory
from app.domain.entities.recommendation_status import RecommendationStatus


@dataclass
class RecommendationFilters:
    competitor_id: int | None = None
    category: RecommendationCategory | None = None
    priority: Priority | None = None
    status: RecommendationStatus | None = None
    search: str | None = None


@dataclass
class RecommendationWithCompetitor:
    recommendation: Recommendation
    competitor_name: str


@dataclass
class RecommendationStats:
    """Aggregate counts over a (filtered) recommendation set — drives KPIs."""

    total: int
    high: int
    medium: int
    low: int
    new: int
    in_progress: int
    implemented: int
    ignored: int
    avg_confidence: float


class RecommendationRepository(ABC):
    @abstractmethod
    def upsert(self, rec: Recommendation) -> Recommendation:
        """Insert, or update an existing (competitor, category) row IN PLACE,
        preserving its current status."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, rec_id: int) -> Recommendation | None:
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: RecommendationFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[RecommendationWithCompetitor], int]:
        raise NotImplementedError

    @abstractmethod
    def update_status(
        self, rec_id: int, status: RecommendationStatus
    ) -> Recommendation | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, rec_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def stats_for_owner(
        self, owner_id: int, filters: RecommendationFilters
    ) -> RecommendationStats:
        raise NotImplementedError

    @abstractmethod
    def best_posting_time(
        self, competitor_id: int
    ) -> tuple[int | None, str | None]:
        """Best (hour-of-day, day-of-week) by average engagement, or (None, None)."""
        raise NotImplementedError
