"""Port for recommendation providers.

The recommendation pipeline depends only on this abstraction. Concrete
providers (mock rule-based today, OpenAI/LLM later) live in the infrastructure
layer and return plain ``RecommendationDraft`` objects built from an already
computed ``RecommendationContext`` (Module 8 benchmark data). No new data.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory


@dataclass
class RecommendationContext:
    """Everything the provider needs to reason about one competitor."""

    competitor_id: int
    competitor_name: str
    total_posts: int
    analyzed_posts: int
    avg_engagement: float
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    posting_frequency_per_week: float
    most_common_content_type: str | None
    most_common_cta: str | None
    platforms: list[str]
    rank: int
    total_competitors: int
    top_hashtags: list[str] = field(default_factory=list)
    top_keywords: list[str] = field(default_factory=list)
    # Peer / overall context to compare against.
    peer_avg_engagement: float = 0.0
    peer_avg_posting_frequency: float = 0.0
    peer_best_sentiment_pct: float = 0.0
    peer_top_hashtags: list[str] = field(default_factory=list)
    peer_top_keywords: list[str] = field(default_factory=list)
    # Best posting time derived from published_at + engagement.
    best_posting_hour: int | None = None
    best_posting_day: str | None = None


@dataclass
class RecommendationDraft:
    """A single generated recommendation (not yet persisted)."""

    category: RecommendationCategory
    priority: Priority
    title: str
    description: str
    reason: str
    confidence_score: float


class RecommendationProvider(ABC):
    """Generates strategic recommendations for one competitor."""

    name: str = "base"

    @abstractmethod
    def recommend(
        self, ctx: RecommendationContext
    ) -> list[RecommendationDraft]:
        """Return recommendation drafts for the given context."""
        raise NotImplementedError
