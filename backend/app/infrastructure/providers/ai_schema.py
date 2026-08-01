"""Strict validation contract for LLM analysis output.

Parsing untrusted model JSON through this schema guarantees: all required keys
present, sentiment/engagement are valid enum members, and confidence_score is a
number in [0, 1]. Anything else raises ``pydantic.ValidationError`` (which the
pipeline turns into an AnalysisFailedError / HTTP 502).
"""

from pydantic import BaseModel, Field, field_validator

from app.application.interfaces.ai_provider import AnalysisResult
from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.sentiment import Sentiment


class LLMAnalysisSchema(BaseModel):
    """Validates + normalizes a provider's raw JSON into an AnalysisResult."""

    sentiment: Sentiment
    tone: str = Field(min_length=1, max_length=50)
    content_type: str = Field(min_length=1, max_length=50)
    language: str = Field(default="en", min_length=1, max_length=50)
    hashtags: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    cta: str | None = None
    engagement_prediction: EngagementLevel
    summary: str = Field(min_length=1)
    confidence_score: float = Field(ge=0.0, le=1.0)

    @field_validator("sentiment", "engagement_prediction", mode="before")
    @classmethod
    def _normalize_enum(cls, value: object) -> object:
        return value.lower() if isinstance(value, str) else value

    @field_validator("cta", mode="before")
    @classmethod
    def _blank_cta_is_none(cls, value: object) -> object:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    def to_result(self) -> AnalysisResult:
        return AnalysisResult(
            sentiment=self.sentiment,
            tone=self.tone,
            content_type=self.content_type,
            language=self.language,
            hashtags=list(self.hashtags),
            keywords=list(self.keywords),
            cta=self.cta,
            engagement_prediction=self.engagement_prediction,
            summary=self.summary,
            confidence_score=self.confidence_score,
        )
