"""Port for hook providers.

The hook pipeline depends only on this abstraction. Concrete providers
(deterministic mock today, OpenAI/LLM later) live in the infrastructure layer
and turn an already-computed ``HookContext`` (built from Module 8 benchmark data
and Module 9 recommendations) into plain ``HookDraft`` objects. No new data.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone


@dataclass
class HookSourceRecommendation:
    """A recommendation a hook may be built from (for recommendation_id linking)."""

    id: int
    category: str
    title: str
    priority: str


@dataclass
class HookContext:
    """Everything a provider needs to write hooks for one competitor."""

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
    # The competitor's recommendations, so a hook can cite one.
    recommendations: list[HookSourceRecommendation] = field(default_factory=list)


@dataclass
class HookDraft:
    """A single generated hook (not yet persisted)."""

    hook_type: HookType
    tone: Tone
    title: str
    hook: str
    reason: str
    confidence_score: float
    recommendation_id: int | None = None


class HookProvider(ABC):
    """Generates marketing hooks for one competitor."""

    name: str = "base"

    @abstractmethod
    def generate(self, ctx: HookContext) -> list[HookDraft]:
        """Return hook drafts for the given context."""
        raise NotImplementedError
