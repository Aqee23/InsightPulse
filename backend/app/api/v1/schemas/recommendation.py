"""Recommendation request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.application.interfaces.recommendation_repository import (
    RecommendationWithCompetitor,
)
from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory
from app.domain.entities.recommendation_status import RecommendationStatus


class RecommendationResponse(BaseModel):
    """A stored recommendation enriched with its competitor name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    competitor_id: int
    competitor_name: str
    category: RecommendationCategory
    priority: Priority
    title: str
    description: str
    reason: str
    confidence_score: float
    status: RecommendationStatus
    provider: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_context(
        cls, ctx: RecommendationWithCompetitor
    ) -> "RecommendationResponse":
        r = ctx.recommendation
        return cls(
            id=r.id,
            competitor_id=r.competitor_id,
            competitor_name=ctx.competitor_name,
            category=r.category,
            priority=r.priority,
            title=r.title,
            description=r.description,
            reason=r.reason,
            confidence_score=r.confidence_score,
            status=r.status,
            provider=r.provider,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )


class RecommendationPage(BaseModel):
    items: list[RecommendationResponse]
    total: int
    page: int
    page_size: int
    pages: int


class BatchRunResponse(BaseModel):
    competitors: int
    generated: int


class RecommendationStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total: int
    high: int
    medium: int
    low: int
    new: int
    in_progress: int
    implemented: int
    ignored: int
    avg_confidence: float


class StatusUpdateRequest(BaseModel):
    status: RecommendationStatus
