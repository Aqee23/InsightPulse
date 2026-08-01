"""Strategy generation use cases.

Builds a StrategyContext from Module 8 benchmark data + Module 9 recommendations
+ Module 10 hooks, runs the provider (which classifies each category as
stop/start/continue), and upserts the results (one row per competitor+category,
preserving user status). No new data or AI analysis is created here.
"""

from collections.abc import Callable
from dataclasses import dataclass
from statistics import mean

from app.application.interfaces.benchmark_repository import BenchmarkFilters
from app.application.interfaces.hook_repository import HookFilters
from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
)
from app.application.interfaces.strategy_provider import (
    StrategyContext,
    StrategyDraft,
    StrategyProvider,
    StrategySourceHook,
    StrategySourceRecommendation,
)
from app.application.interfaces.strategy_repository import (
    StrategyFilters,
    StrategyRepository,
    StrategyStats,
    StrategyWithCompetitor,
)
from app.application.services.benchmark_service import BenchmarkService
from app.application.services.competitor_service import CompetitorService
from app.application.services.hook_service import HookService
from app.application.services.recommendation_service import RecommendationService
from app.domain.entities.strategy import Strategy
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.user import User
from app.domain.exceptions import CompetitorNotFoundError, StrategyNotFoundError
from app.infrastructure.providers import get_strategy_provider


@dataclass
class BatchResult:
    competitors: int
    generated: int


class StrategyService:
    def __init__(
        self,
        strategies: StrategyRepository,
        benchmark: BenchmarkService,
        recommendations: RecommendationService,
        hooks: HookService,
        competitors: CompetitorService,
        provider_factory: Callable[[], StrategyProvider] = get_strategy_provider,
    ) -> None:
        self._strategies = strategies
        self._benchmark = benchmark
        self._recommendations = recommendations
        self._hooks = hooks
        self._competitors = competitors
        self._provider_factory = provider_factory

    # ── generation ───────────────────────────────────────────────────────
    def _source_recs(
        self, requester: User, competitor_id: int
    ) -> list[StrategySourceRecommendation]:
        items, _ = self._recommendations.list_for(
            requester,
            RecommendationFilters(competitor_id=competitor_id),
            page=1,
            page_size=100,
        )
        return [
            StrategySourceRecommendation(
                id=r.recommendation.id,
                category=r.recommendation.category.value,
                title=r.recommendation.title,
            )
            for r in items
        ]

    def _source_hooks(
        self, requester: User, competitor_id: int
    ) -> list[StrategySourceHook]:
        items, _ = self._hooks.list_for(
            requester,
            HookFilters(competitor_id=competitor_id),
            page=1,
            page_size=100,
        )
        return [
            StrategySourceHook(
                id=h.hook.id,
                hook_type=h.hook.hook_type.value,
                title=h.hook.title,
            )
            for h in items
        ]

    def _context(
        self, target, peers, overview, recs, hooks
    ) -> StrategyContext:
        return StrategyContext(
            competitor_id=target.competitor_id,
            competitor_name=target.competitor_name,
            rank=target.rank,
            total_competitors=overview.total_competitors,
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
            recommendations=recs,
            hooks=hooks,
        )

    def _generate_for(
        self, requester: User, target, peers, overview
    ) -> list[Strategy]:
        recs = self._source_recs(requester, target.competitor_id)
        hooks = self._source_hooks(requester, target.competitor_id)
        ctx = self._context(target, peers, overview, recs, hooks)
        provider = self._provider_factory()
        drafts = provider.generate(ctx)
        return [
            self._strategies.upsert(
                self._draft_to_strategy(
                    target.competitor_id, d, provider.name
                )
            )
            for d in drafts
        ]

    @staticmethod
    def _draft_to_strategy(
        competitor_id: int, d: StrategyDraft, provider_name: str
    ) -> Strategy:
        return Strategy(
            competitor_id=competitor_id,
            category=d.category,
            strategy_type=d.strategy_type,
            title=d.title,
            description=d.description,
            reason=d.reason,
            confidence_score=d.confidence_score,
            recommendation_id=d.recommendation_id,
            hook_id=d.hook_id,
            provider=provider_name,
        )

    # ── use cases ────────────────────────────────────────────────────────
    def run(
        self, requester: User, competitor_id: int
    ) -> list[StrategyWithCompetitor]:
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
        strategies = self._generate_for(requester, target, peers, overview)
        return [
            StrategyWithCompetitor(
                strategy=s, competitor_name=target.competitor_name
            )
            for s in strategies
        ]

    def run_all(self, requester: User) -> BatchResult:
        compare = self._benchmark.compare(requester, BenchmarkFilters())
        overview = self._benchmark.overview(requester, BenchmarkFilters())
        generated = 0
        for target in compare:
            peers = [
                b for b in compare if b.competitor_id != target.competitor_id
            ]
            generated += len(
                self._generate_for(requester, target, peers, overview)
            )
        return BatchResult(competitors=len(compare), generated=generated)

    def list_for(
        self,
        requester: User,
        filters: StrategyFilters,
        *,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[StrategyWithCompetitor], int]:
        return self._strategies.list_for_owner(
            requester.id,
            filters=filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            order=order,
        )

    def stats(self, requester: User, filters: StrategyFilters) -> StrategyStats:
        return self._strategies.stats_for_owner(requester.id, filters)

    def get_for(
        self, requester: User, strategy_id: int
    ) -> StrategyWithCompetitor:
        strategy = self._strategies.get_by_id(strategy_id)
        if strategy is None:
            raise StrategyNotFoundError()
        try:
            competitor = self._competitors.get_for(
                requester, strategy.competitor_id
            )
        except CompetitorNotFoundError:
            raise StrategyNotFoundError() from None
        return StrategyWithCompetitor(
            strategy=strategy, competitor_name=competitor.company_name
        )

    def update_status(
        self, requester: User, strategy_id: int, status: StrategyStatus
    ) -> StrategyWithCompetitor:
        strategy = self._strategies.get_by_id(strategy_id)
        if strategy is None:
            raise StrategyNotFoundError()
        try:
            competitor = self._competitors.get_for(
                requester, strategy.competitor_id
            )
        except CompetitorNotFoundError:
            raise StrategyNotFoundError() from None
        updated = self._strategies.update_status(strategy_id, status)
        assert updated is not None  # existence just verified
        return StrategyWithCompetitor(
            strategy=updated, competitor_name=competitor.company_name
        )

    def delete_for(self, requester: User, strategy_id: int) -> None:
        strategy = self._strategies.get_by_id(strategy_id)
        if strategy is None:
            raise StrategyNotFoundError()
        try:
            self._competitors.get_for(requester, strategy.competitor_id)
        except CompetitorNotFoundError:
            raise StrategyNotFoundError() from None
        self._strategies.delete(strategy_id)
