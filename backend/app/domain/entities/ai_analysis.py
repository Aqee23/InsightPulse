"""AIAnalysis domain entity (pure Python)."""

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.sentiment import Sentiment


@dataclass
class AIAnalysis:
    """Structured AI-generated insights for a single post (one-to-one)."""

    post_id: int
    sentiment: Sentiment
    tone: str
    content_type: str
    language: str
    engagement_prediction: EngagementLevel
    summary: str
    confidence_score: float
    hashtags: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    cta: str | None = None
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
