"""Port for AI content-analysis providers.

The analysis pipeline depends only on this abstraction. Concrete providers
(mock today, OpenAI/Claude/etc. later) live in the infrastructure layer and
return a plain ``AnalysisResult`` — they never touch the database or ORM.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.sentiment import Sentiment


@dataclass
class AnalysisInput:
    """The post content handed to a provider for analysis."""

    caption: str | None
    platform: str
    media_type: str
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0


@dataclass
class AnalysisResult:
    """Structured insights returned by a provider (maps to AIAnalysis)."""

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


class AIProvider(ABC):
    """Analyzes a single post's content into structured insights."""

    name: str = "base"

    @abstractmethod
    def analyze(self, content: AnalysisInput) -> AnalysisResult:
        """Return structured insights for the given post content."""
        raise NotImplementedError
