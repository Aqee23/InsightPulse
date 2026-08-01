"""Strategy domain entity (pure Python)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.strategy_type import StrategyType


@dataclass
class Strategy:
    """A generated Stop/Start/Continue strategy for a competitor."""

    competitor_id: int
    category: StrategyCategory
    strategy_type: StrategyType
    title: str
    description: str
    reason: str
    confidence_score: float
    recommendation_id: int | None = None
    hook_id: int | None = None
    provider: str = "mock"
    status: StrategyStatus = StrategyStatus.NEW
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
