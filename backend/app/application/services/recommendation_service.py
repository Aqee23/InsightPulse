"""Recommendation use cases.

Builds a RecommendationContext from Module 8 benchmark data (which itself reuses
Module 6 posts + Module 7 analysis), runs the provider, and upserts the results
(one row per competitor+category, preserving user status). No new data or AI
analysis is created here.
"""

from collections.abc import Callable
from dataclasses import dataclass
from statistics import mean

from app.application.interfaces.benchmark_repository import BenchmarkFilters
from app.application.interfaces.recommendation_provider import (
    RecommendationContext,
    RecommendationDraft,
    RecommendationProvider,
)
from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
    RecommendationRepository,
    RecommendationStats,
    RecommendationWithCompetitor,
)
from app.application.services.benchmark_service import BenchmarkService
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.recommendation import Recommendation
from app.domain.entities.recommendation_status import RecommendationStatus
from app.domain.entities.user import User
from app.domain.exceptions import (
    CompetitorNotFoundError,
    RecommendationNotFoundError,
)
from app.infrastructure.providers import get_recommendation_provider


@dataclass
class BatchResult:
    competitors: int
    generated: int


class RecommendationService:
    def __init__(
        self,
        recommendations: RecommendationRepository,
        benchmark: BenchmarkService,
        competitors: CompetitorService,
        provider_factory: Callable[
            [], RecommendationProvider
        ] = get_recommendation_provider,
    ) -> None:
        self._recs = recommendations
        self._benchmark = benchmark
        self._competitors = competitors
        self._provider_factory = provider_factory

    # ── generation ───────────────────────────────────────────────────────
    def _context(self, target, peers, overview) -> RecommendationContext:
        hour, day = self._recs.best_posting_time(target.competitor_id)
        return RecommendationContext(
            competitor_id=target.competitor_id,
            competitor_name=target.competitor_name,
            total_posts=target.total_posts,
            analyzed_posts=target.analyzed_posts,
            avg_engagement=target.avg_engagement,
            positive_pct=target.positive_pct,
            neutral_pct=target.neutral_pct,
            negative_pct=target.negative_pct,
            posting_frequency_per_week=target.posting_frequency_per_week,
            most_common_content_type=target.most_common_content_type,
            most_common_cta=target.most_common_cta,
            platforms=target.platforms,
            rank=target.rank,
            total_competitors=overview.total_competitors,
            top_hashtags=[t.term for t in target.top_hashtags],
            top_keywords=[t.term for t in target.top_keywords],
            peer_avg_engagement=(
                mean([p.avg_engagement for p in peers])
                if peers
                else target.avg_engagement
            ),
            peer_avg_posting_frequency=(
                mean([p.posting_frequency_per_week for p in peers])
                if peers
                else target.posting_frequency_per_week
            ),
            peer_best_sentiment_pct=max(
                [p.positive_pct for p in peers], default=target.positive_pct
            ),
            peer_top_hashtags=[t.term for t in overview.top_hashtags],
            peer_top_keywords=[t.term for t in overview.top_keywords],
            best_posting_hour=hour,
            best_posting_day=day,
        )

    def _generate_for(self, target, peers, overview) -> list[Recommendation]:
        ctx = self._context(target, peers, overview)
        provider = self._provider_factory()
        drafts = provider.recommend(ctx)
        return [
            self._recs.upsert(
                self._draft_to_rec(target.competitor_id, d, provider.name)
            )
            for d in drafts
        ]

    @staticmethod
    def _draft_to_rec(
        competitor_id: int, d: RecommendationDraft, provider: str
    ) -> Recommendation:
        return Recommendation(
            competitor_id=competitor_id,
            category=d.category,
            priority=d.priority,
            title=d.title,
            description=d.description,
            reason=d.reason,
            confidence_score=d.confidence_score,
            provider=provider,
        )

    # ── use cases ────────────────────────────────────────────────────────
    def run(
        self, requester: User, competitor_id: int
    ) -> list[RecommendationWithCompetitor]:
        self._competitors.get_for(requester, competitor_id)  # ownership (404)
        compare = self._benchmark.compare(requester, BenchmarkFilters())
        overview = self._benchmark.overview(requester, BenchmarkFilters())
        target = next(
            (b for b in compare if b.competitor_id == competitor_id), None
        )
        if target is None:  # competitor with no posts yet
            target = self._benchmark.competitor(
                requester, competitor_id, BenchmarkFilters()
            )
        peers = [b for b in compare if b.competitor_id != competitor_id]
        recs = self._generate_for(target, peers, overview)
        return [
            RecommendationWithCompetitor(
                recommendation=r, competitor_name=target.competitor_name
            )
            for r in recs
        ]

    def run_all(self, requester: User) -> BatchResult:
        compare = self._benchmark.compare(requester, BenchmarkFilters())
        overview = self._benchmark.overview(requester, BenchmarkFilters())
        generated = 0
        for target in compare:
            peers = [
                b for b in compare if b.competitor_id != target.competitor_id
            ]
            generated += len(self._generate_for(target, peers, overview))
        return BatchResult(competitors=len(compare), generated=generated)

    def list_for(
        self,
        requester: User,
        filters: RecommendationFilters,
        *,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[RecommendationWithCompetitor], int]:
        return self._recs.list_for_owner(
            requester.id,
            filters=filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            order=order,
        )

    def stats(
        self, requester: User, filters: RecommendationFilters
    ) -> RecommendationStats:
        return self._recs.stats_for_owner(requester.id, filters)

    def get_for(
        self, requester: User, rec_id: int
    ) -> RecommendationWithCompetitor:
        rec = self._recs.get_by_id(rec_id)
        if rec is None:
            raise RecommendationNotFoundError()
        try:
            competitor = self._competitors.get_for(requester, rec.competitor_id)
        except CompetitorNotFoundError:
            raise RecommendationNotFoundError() from None
        return RecommendationWithCompetitor(
            recommendation=rec, competitor_name=competitor.company_name
        )

    def update_status(
        self, requester: User, rec_id: int, status: RecommendationStatus
    ) -> RecommendationWithCompetitor:
        rec = self._recs.get_by_id(rec_id)
        if rec is None:
            raise RecommendationNotFoundError()
        try:
            competitor = self._competitors.get_for(requester, rec.competitor_id)
        except CompetitorNotFoundError:
            raise RecommendationNotFoundError() from None
        updated = self._recs.update_status(rec_id, status)
        assert updated is not None  # existence just verified
        return RecommendationWithCompetitor(
            recommendation=updated, competitor_name=competitor.company_name
        )

    def delete_for(self, requester: User, rec_id: int) -> None:
        rec = self._recs.get_by_id(rec_id)
        if rec is None:
            raise RecommendationNotFoundError()
        try:
            self._competitors.get_for(requester, rec.competitor_id)
        except CompetitorNotFoundError:
            raise RecommendationNotFoundError() from None
        self._recs.delete(rec_id)
