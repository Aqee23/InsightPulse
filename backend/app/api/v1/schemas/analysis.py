"""AI-analysis response + pagination schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.application.interfaces.ai_analysis_repository import (
    AIAnalysisWithContext,
)
from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.platform import Platform
from app.domain.entities.sentiment import Sentiment


class AnalysisResponse(BaseModel):
    """A stored AI analysis enriched with its post/account/competitor context."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    social_account_id: int
    competitor_id: int
    competitor_name: str
    platform: Platform
    username: str
    post_caption: str | None
    sentiment: Sentiment
    tone: str
    content_type: str
    language: str
    hashtags: list[str]
    keywords: list[str]
    cta: str | None
    engagement_prediction: EngagementLevel
    summary: str
    confidence_score: float
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_context(cls, ctx: AIAnalysisWithContext) -> "AnalysisResponse":
        a = ctx.analysis
        return cls(
            id=a.id,
            post_id=a.post_id,
            social_account_id=ctx.social_account_id,
            competitor_id=ctx.competitor_id,
            competitor_name=ctx.competitor_name,
            platform=ctx.platform,
            username=ctx.username,
            post_caption=ctx.post_caption,
            sentiment=a.sentiment,
            tone=a.tone,
            content_type=a.content_type,
            language=a.language,
            hashtags=a.hashtags,
            keywords=a.keywords,
            cta=a.cta,
            engagement_prediction=a.engagement_prediction,
            summary=a.summary,
            confidence_score=a.confidence_score,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )


class AnalysisPage(BaseModel):
    """One page of analyses (history)."""

    items: list[AnalysisResponse]
    total: int
    page: int
    page_size: int
    pages: int


class BatchRunResponse(BaseModel):
    """Outcome of a batch run over a competitor's posts."""

    total: int
    analyzed: int
    skipped: int
    failed: int
