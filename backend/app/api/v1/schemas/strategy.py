"""Strategy request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.application.interfaces.strategy_repository import (
    StrategyWithCompetitor,
)
from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.strategy_type import StrategyType


class StrategyResponse(BaseModel):
    """A stored strategy enriched with its competitor name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    competitor_id: int
    competitor_name: str
    recommendation_id: int | None
    hook_id: int | None
    category: StrategyCategory
    strategy_type: StrategyType
    title: str
    description: str
    reason: str
    confidence_score: float
    provider: str
    status: StrategyStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_context(cls, ctx: StrategyWithCompetitor) -> "StrategyResponse":
        s = ctx.strategy
        return cls(
            id=s.id,
            competitor_id=s.competitor_id,
            competitor_name=ctx.competitor_name,
            recommendation_id=s.recommendation_id,
            hook_id=s.hook_id,
            category=s.category,
            strategy_type=s.strategy_type,
            title=s.title,
            description=s.description,
            reason=s.reason,
            confidence_score=s.confidence_score,
            provider=s.provider,
            status=s.status,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )


class StrategyPage(BaseModel):
    items: list[StrategyResponse]
    total: int
    page: int
    page_size: int
    pages: int


class BatchRunResponse(BaseModel):
    competitors: int
    generated: int


class StrategyStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total: int
    stop: int
    start: int
    continue_: int
    new: int
    approved: int
    implemented: int
    ignored: int
    avg_confidence: float


class StatusUpdateRequest(BaseModel):
    status: StrategyStatus
