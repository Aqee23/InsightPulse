"""Competitor benchmarking use cases (aggregation + rankings).

Reads only stored Module 6/7 data via the BenchmarkRepository. No AI calls.
Ownership is enforced through the competitor.
"""

from dataclasses import replace

from app.application.interfaces.benchmark_repository import (
    BenchmarkFilters,
    BenchmarkOverview,
    BenchmarkRepository,
    CompetitorBenchmark,
    TermCount,
    TrendPoint,
)
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.user import User

# Metrics a client may rank by (whitelist).
RANKABLE = {
    "avg_engagement",
    "avg_likes",
    "avg_comments",
    "avg_views",
    "total_posts",
    "positive_pct",
    "posting_frequency_per_week",
}


class BenchmarkService:
    def __init__(
        self,
        benchmarks: BenchmarkRepository,
        competitors: CompetitorService,
    ) -> None:
        self._benchmarks = benchmarks
        self._competitors = competitors

    def _ranked(
        self, items: list[CompetitorBenchmark], by: str = "avg_engagement"
    ) -> list[CompetitorBenchmark]:
        key = by if by in RANKABLE else "avg_engagement"
        ordered = sorted(items, key=lambda b: getattr(b, key), reverse=True)
        for i, b in enumerate(ordered, start=1):
            b.rank = i
        return ordered

    def _attach_terms(
        self,
        owner_id: int,
        filters: BenchmarkFilters,
        items: list[CompetitorBenchmark],
    ) -> None:
        if not items:
            return
        hashtags = self._benchmarks.top_terms_by_competitor(
            owner_id, filters, "hashtags", limit=5
        )
        keywords = self._benchmarks.top_terms_by_competitor(
            owner_id, filters, "keywords", limit=5
        )
        for b in items:
            b.top_hashtags = hashtags.get(b.competitor_id, [])
            b.top_keywords = keywords.get(b.competitor_id, [])

    def compare(
        self, requester: User, filters: BenchmarkFilters
    ) -> list[CompetitorBenchmark]:
        items = self._benchmarks.competitor_aggregates(requester.id, filters)
        self._attach_terms(requester.id, filters, items)
        return self._ranked(items)

    def trends(
        self, requester: User, filters: BenchmarkFilters
    ) -> list[TrendPoint]:
        return self._benchmarks.trends(requester.id, filters)

    def top_terms(
        self,
        requester: User,
        filters: BenchmarkFilters,
        field: str = "keywords",
        limit: int = 10,
    ) -> list[TermCount]:
        return self._benchmarks.top_terms(requester.id, filters, field, limit)

    def rankings(
        self,
        requester: User,
        filters: BenchmarkFilters,
        by: str = "avg_engagement",
    ) -> list[CompetitorBenchmark]:
        items = self._benchmarks.competitor_aggregates(requester.id, filters)
        return self._ranked(items, by)

    def competitor(
        self, requester: User, competitor_id: int, filters: BenchmarkFilters
    ) -> CompetitorBenchmark:
        # Ownership + existence (404 if not owned); returns the entity too.
        competitor = self._competitors.get_for(requester, competitor_id)
        scoped = replace(filters, competitor_ids=[competitor_id])
        items = self._benchmarks.competitor_aggregates(requester.id, scoped)
        if items:
            self._attach_terms(requester.id, scoped, items)
            items[0].rank = 1
            return items[0]
        # Owned competitor with no posts yet -> a zeroed benchmark.
        return CompetitorBenchmark(
            competitor_id=competitor.id,
            competitor_name=competitor.company_name,
            industry=competitor.industry,
            total_posts=0,
            analyzed_posts=0,
            avg_likes=0.0,
            avg_comments=0.0,
            avg_views=0.0,
            avg_shares=0.0,
            avg_engagement=0.0,
            positive_pct=0.0,
            neutral_pct=0.0,
            negative_pct=0.0,
            mixed_pct=0.0,
            posting_frequency_per_week=0.0,
            platforms=[],
            rank=1,
        )

    def overview(
        self, requester: User, filters: BenchmarkFilters
    ) -> BenchmarkOverview:
        items = self._ranked(
            self._benchmarks.competitor_aggregates(requester.id, filters)
        )
        total_competitors = self._benchmarks.count_competitors(requester.id)
        total_posts = sum(b.total_posts for b in items)
        total_analyzed = sum(b.analyzed_posts for b in items)
        avg_engagement = (
            round(
                sum(b.avg_engagement * b.total_posts for b in items) / total_posts,
                1,
            )
            if total_posts
            else 0.0
        )
        platform_dist = self._benchmarks.platform_distribution(
            requester.id, filters
        )
        best = max(
            (b for b in items if b.analyzed_posts > 0),
            key=lambda b: b.positive_pct,
            default=None,
        )
        return BenchmarkOverview(
            total_competitors=total_competitors,
            total_posts=total_posts,
            total_analyzed=total_analyzed,
            avg_engagement=avg_engagement,
            top_competitor=items[0].competitor_name if items else None,
            most_active_platform=platform_dist[0].term if platform_dist else None,
            best_sentiment_competitor=best.competitor_name if best else None,
            best_sentiment_positive_pct=best.positive_pct if best else 0.0,
            platform_distribution=platform_dist,
            top_hashtags=self._benchmarks.top_terms(
                requester.id, filters, "hashtags", limit=10
            ),
            top_keywords=self._benchmarks.top_terms(
                requester.id, filters, "keywords", limit=10
            ),
        )
