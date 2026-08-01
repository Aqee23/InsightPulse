"""Hook generation use cases.

Builds a HookContext from Module 8 benchmark data + the competitor's Module 9
recommendations, runs the provider, and upserts the results (one row per
competitor+hook_type, preserving user status). No new data or AI analysis is
created here.
"""

from collections.abc import Callable
from dataclasses import dataclass

from app.application.interfaces.benchmark_repository import BenchmarkFilters
from app.application.interfaces.hook_provider import (
    HookContext,
    HookDraft,
    HookProvider,
    HookSourceRecommendation,
)
from app.application.interfaces.hook_repository import (
    HookFilters,
    HookRepository,
    HookStats,
    HookWithCompetitor,
)
from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
)
from app.application.services.benchmark_service import BenchmarkService
from app.application.services.competitor_service import CompetitorService
from app.application.services.recommendation_service import RecommendationService
from app.domain.entities.hook import Hook
from app.domain.entities.hook_status import HookStatus
from app.domain.entities.user import User
from app.domain.exceptions import CompetitorNotFoundError, HookNotFoundError
from app.infrastructure.providers import get_hook_provider


@dataclass
class BatchResult:
    competitors: int
    generated: int


class HookService:
    def __init__(
        self,
        hooks: HookRepository,
        benchmark: BenchmarkService,
        recommendations: RecommendationService,
        competitors: CompetitorService,
        provider_factory: Callable[[], HookProvider] = get_hook_provider,
    ) -> None:
        self._hooks = hooks
        self._benchmark = benchmark
        self._recommendations = recommendations
        self._competitors = competitors
        self._provider_factory = provider_factory

    # ── generation ───────────────────────────────────────────────────────
    def _source_recs(
        self, requester: User, competitor_id: int
    ) -> list[HookSourceRecommendation]:
        items, _total = self._recommendations.list_for(
            requester,
            RecommendationFilters(competitor_id=competitor_id),
            page=1,
            page_size=100,
        )
        return [
            HookSourceRecommendation(
                id=r.recommendation.id,
                category=r.recommendation.category.value,
                title=r.recommendation.title,
                priority=r.recommendation.priority.value,
            )
            for r in items
        ]

    def _context(
        self, target, total_competitors: int, recs
    ) -> HookContext:
        return HookContext(
            competitor_id=target.competitor_id,
            competitor_name=target.competitor_name,
            rank=target.rank,
            total_competitors=total_competitors,
            total_posts=target.total_posts,
            analyzed_posts=target.analyzed_posts,
            avg_engagement=target.avg_engagement,
            positive_pct=target.positive_pct,
            neutral_pct=target.neutral_pct,
            negative_pct=target.negative_pct,
            posting_frequency_per_week=target.posting_frequency_per_week,
            most_common_content_type=target.most_common_content_type,
            most_common_cta=target.most_common_cta,
            top_hashtags=[t.term for t in target.top_hashtags],
            top_keywords=[t.term for t in target.top_keywords],
            platforms=target.platforms,
            recommendations=recs,
        )

    def _generate_for(
        self, requester: User, target, total_competitors: int
    ) -> list[Hook]:
        recs = self._source_recs(requester, target.competitor_id)
        ctx = self._context(target, total_competitors, recs)
        provider = self._provider_factory()
        drafts = provider.generate(ctx)
        return [
            self._hooks.upsert(
                self._draft_to_hook(target.competitor_id, d, provider.name)
            )
            for d in drafts
        ]

    @staticmethod
    def _draft_to_hook(
        competitor_id: int, d: HookDraft, provider_name: str
    ) -> Hook:
        return Hook(
            competitor_id=competitor_id,
            hook_type=d.hook_type,
            tone=d.tone,
            title=d.title,
            hook=d.hook,
            reason=d.reason,
            confidence_score=d.confidence_score,
            recommendation_id=d.recommendation_id,
            provider=provider_name,
        )

    # ── use cases ────────────────────────────────────────────────────────
    def run(
        self, requester: User, competitor_id: int
    ) -> list[HookWithCompetitor]:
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
        hooks = self._generate_for(
            requester, target, overview.total_competitors
        )
        return [
            HookWithCompetitor(hook=h, competitor_name=target.competitor_name)
            for h in hooks
        ]

    def run_all(self, requester: User) -> BatchResult:
        compare = self._benchmark.compare(requester, BenchmarkFilters())
        overview = self._benchmark.overview(requester, BenchmarkFilters())
        generated = 0
        for target in compare:
            generated += len(
                self._generate_for(requester, target, overview.total_competitors)
            )
        return BatchResult(competitors=len(compare), generated=generated)

    def list_for(
        self,
        requester: User,
        filters: HookFilters,
        *,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[HookWithCompetitor], int]:
        return self._hooks.list_for_owner(
            requester.id,
            filters=filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            order=order,
        )

    def stats(self, requester: User, filters: HookFilters) -> HookStats:
        return self._hooks.stats_for_owner(requester.id, filters)

    def get_for(self, requester: User, hook_id: int) -> HookWithCompetitor:
        hook = self._hooks.get_by_id(hook_id)
        if hook is None:
            raise HookNotFoundError()
        try:
            competitor = self._competitors.get_for(requester, hook.competitor_id)
        except CompetitorNotFoundError:
            raise HookNotFoundError() from None
        return HookWithCompetitor(
            hook=hook, competitor_name=competitor.company_name
        )

    def update_status(
        self, requester: User, hook_id: int, status: HookStatus
    ) -> HookWithCompetitor:
        hook = self._hooks.get_by_id(hook_id)
        if hook is None:
            raise HookNotFoundError()
        try:
            competitor = self._competitors.get_for(requester, hook.competitor_id)
        except CompetitorNotFoundError:
            raise HookNotFoundError() from None
        updated = self._hooks.update_status(hook_id, status)
        assert updated is not None  # existence just verified
        return HookWithCompetitor(
            hook=updated, competitor_name=competitor.company_name
        )

    def delete_for(self, requester: User, hook_id: int) -> None:
        hook = self._hooks.get_by_id(hook_id)
        if hook is None:
            raise HookNotFoundError()
        try:
            self._competitors.get_for(requester, hook.competitor_id)
        except CompetitorNotFoundError:
            raise HookNotFoundError() from None
        self._hooks.delete(hook_id)
