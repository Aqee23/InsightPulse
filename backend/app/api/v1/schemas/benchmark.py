"""Benchmark response schemas (read models -> API)."""

from pydantic import BaseModel, ConfigDict


class TermCountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    term: str
    count: int


class CompetitorBenchmarkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
    most_common_tone: str | None
    most_common_content_type: str | None
    most_common_cta: str | None
    top_hashtags: list[TermCountResponse]
    top_keywords: list[TermCountResponse]
    rank: int


class BenchmarkOverviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_competitors: int
    total_posts: int
    total_analyzed: int
    avg_engagement: float
    top_competitor: str | None
    most_active_platform: str | None
    best_sentiment_competitor: str | None
    best_sentiment_positive_pct: float
    platform_distribution: list[TermCountResponse]
    top_hashtags: list[TermCountResponse]
    top_keywords: list[TermCountResponse]


class TrendPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    period: str
    posts: int
    avg_engagement: float
    positive: int
    neutral: int
    negative: int
