"""Recommendation domain entity (pure Python)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory
from app.domain.entities.recommendation_status import RecommendationStatus


@dataclass
class Recommendation:
    """A stored strategic recommendation for a competitor."""

    competitor_id: int
    category: RecommendationCategory
    priority: Priority
    title: str
    description: str
    reason: str
    confidence_score: float
    status: RecommendationStatus = RecommendationStatus.NEW
    provider: str = "mock"
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
