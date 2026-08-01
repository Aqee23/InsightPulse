"""Read models + repository port for competitor benchmarking.

Benchmarks are computed on demand from existing tables (competitors →
social_accounts → posts → ai_analyses). No AI, no new persistence.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

from app.domain.entities.platform import Platform
from app.domain.entities.sentiment import Sentiment


@dataclass
class BenchmarkFilters:
    """Optional filters applied to every benchmark query (owner is implicit)."""

    competitor_ids: list[int] | None = None
    platform: Platform | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    content_type: str | None = None
    sentiment: Sentiment | None = None


@dataclass
class TermCount:
    term: str
    count: int


@dataclass
class TrendPoint:
    """One weekly bucket of activity across the (filtered) competitors."""

    period: str  # ISO date of the week start
    posts: int
    avg_engagement: float
    positive: int
    neutral: int
    negative: int


@dataclass
class CompetitorBenchmark:
    """All benchmark metrics for one competitor."""

    competitor_id: int
    competitor_name: str
    industry: str | None
    total_posts: int
    analyzed_posts: int
    avg_likes: float
    avg_comments: float
    avg_views: float
    avg_shares: float
    avg_engagement: float
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    mixed_pct: float
    posting_frequency_per_week: float
    platforms: list[str]
    most_common_tone: str | None = None
    most_common_content_type: str | None = None
    most_common_cta: str | None = None
    top_hashtags: list[TermCount] = field(default_factory=list)
    top_keywords: list[TermCount] = field(default_factory=list)
    rank: int = 0


@dataclass
class BenchmarkOverview:
    """Cross-competitor headline numbers for the dashboard."""

    total_competitors: int
    total_posts: int
    total_analyzed: int
    avg_engagement: float
    top_competitor: str | None
    most_active_platform: str | None
    best_sentiment_competitor: str | None
    best_sentiment_positive_pct: float
    platform_distribution: list[TermCount] = field(default_factory=list)
    top_hashtags: list[TermCount] = field(default_factory=list)
    top_keywords: list[TermCount] = field(default_factory=list)


class BenchmarkRepository(ABC):
    @abstractmethod
    def competitor_aggregates(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list[CompetitorBenchmark]:
        """Per-competitor benchmark rows for competitors that have posts."""
        raise NotImplementedError

    @abstractmethod
    def count_competitors(self, owner_id: int) -> int:
        """Total competitors owned by the user."""
        raise NotImplementedError

    @abstractmethod
    def platform_distribution(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list[TermCount]:
        """Post counts per platform (highest first)."""
        raise NotImplementedError

    @abstractmethod
    def top_terms(
        self, owner_id: int, filters: BenchmarkFilters, field: str, limit: int = 10
    ) -> list[TermCount]:
        """Most frequent hashtags/keywords overall (field in {hashtags, keywords})."""
        raise NotImplementedError

    @abstractmethod
    def top_terms_by_competitor(
        self, owner_id: int, filters: BenchmarkFilters, field: str, limit: int = 5
    ) -> dict[int, list[TermCount]]:
        """Top hashtags/keywords per competitor id."""
        raise NotImplementedError

    @abstractmethod
    def trends(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list["TrendPoint"]:
        """Weekly time series of posts, engagement and sentiment."""
        raise NotImplementedError
