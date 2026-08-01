"""Repository port for strategy persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities.strategy import Strategy
from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.strategy_type import StrategyType


@dataclass
class StrategyFilters:
    competitor_id: int | None = None
    strategy_type: StrategyType | None = None
    category: StrategyCategory | None = None
    status: StrategyStatus | None = None
    search: str | None = None


@dataclass
class StrategyWithCompetitor:
    strategy: Strategy
    competitor_name: str


@dataclass
class StrategyStats:
    """Aggregate counts over a (filtered) strategy set — drives KPIs."""

    total: int
    stop: int
    start: int
    continue_: int
    new: int
    approved: int
    implemented: int
    ignored: int
    avg_confidence: float


class StrategyRepository(ABC):
    @abstractmethod
    def upsert(self, strategy: Strategy) -> Strategy:
        """Insert, or update an existing (competitor, category) row IN PLACE,
        preserving its current status."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, strategy_id: int) -> Strategy | None:
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: StrategyFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[StrategyWithCompetitor], int]:
        raise NotImplementedError

    @abstractmethod
    def update_status(
        self, strategy_id: int, status: StrategyStatus
    ) -> Strategy | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, strategy_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def stats_for_owner(
        self, owner_id: int, filters: StrategyFilters
    ) -> StrategyStats:
        raise NotImplementedError
