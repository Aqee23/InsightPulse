"""Port for strategy providers.

Concrete providers turn an already-computed ``StrategyContext`` (built from
Module 8 benchmark data + Module 9 recommendations + Module 10 hooks) into plain
``StrategyDraft`` objects, classifying each category as stop / start / continue.
No new data.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_type import StrategyType


@dataclass
class StrategySourceRecommendation:
    id: int
    category: str
    title: str


@dataclass
class StrategySourceHook:
    id: int
    hook_type: str
    title: str


@dataclass
class StrategyContext:
    """Everything a provider needs to reason about one competitor."""

    competitor_id: int
    competitor_name: str
    rank: int
    total_competitors: int
    total_posts: int
    analyzed_posts: int
    avg_engagement: float
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    posting_frequency_per_week: float
    most_common_content_type: str | None = None
    most_common_cta: str | None = None
    top_hashtags: list[str] = field(default_factory=list)
    top_keywords: list[str] = field(default_factory=list)
    best_posting_hour: int | None = None
    best_posting_day: str | None = None
    platforms: list[str] = field(default_factory=list)
    # Peer / overall context to compare against.
    peer_avg_engagement: float = 0.0
    peer_avg_posting_frequency: float = 0.0
    peer_best_sentiment_pct: float = 0.0
    peer_top_hashtags: list[str] = field(default_factory=list)
    peer_top_keywords: list[str] = field(default_factory=list)
    # Existing outputs a strategy can be built from / linked to.
    recommendations: list[StrategySourceRecommendation] = field(
        default_factory=list
    )
    hooks: list[StrategySourceHook] = field(default_factory=list)


@dataclass
class StrategyDraft:
    """A single generated strategy (not yet persisted)."""

    category: StrategyCategory
    strategy_type: StrategyType
    title: str
    description: str
    reason: str
    confidence_score: float
    recommendation_id: int | None = None
    hook_id: int | None = None


class StrategyProvider(ABC):
    """Generates Stop/Start/Continue strategies for one competitor."""

    name: str = "base"

    @abstractmethod
    def generate(self, ctx: StrategyContext) -> list[StrategyDraft]:
        """Return strategy drafts for the given context."""
        raise NotImplementedError
