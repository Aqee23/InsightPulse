"""Repository port for hook persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities.hook import Hook
from app.domain.entities.hook_status import HookStatus
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone


@dataclass
class HookFilters:
    competitor_id: int | None = None
    hook_type: HookType | None = None
    tone: Tone | None = None
    status: HookStatus | None = None
    search: str | None = None


@dataclass
class HookWithCompetitor:
    hook: Hook
    competitor_name: str


@dataclass
class HookStats:
    """Aggregate counts over a (filtered) hook set — drives KPIs."""

    total: int
    high_confidence: int
    copied: int
    approved: int
    rejected: int
    new: int
    avg_confidence: float
    generated_today: int


class HookRepository(ABC):
    @abstractmethod
    def upsert(self, hook: Hook) -> Hook:
        """Insert, or update an existing (competitor, hook_type) row IN PLACE,
        preserving its current status."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, hook_id: int) -> Hook | None:
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: HookFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[HookWithCompetitor], int]:
        raise NotImplementedError

    @abstractmethod
    def update_status(
        self, hook_id: int, status: HookStatus
    ) -> Hook | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, hook_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def stats_for_owner(
        self, owner_id: int, filters: HookFilters
    ) -> HookStats:
        raise NotImplementedError
