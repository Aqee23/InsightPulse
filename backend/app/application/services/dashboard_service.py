"""Executive dashboard aggregation (Module 10).

A thin *composition* layer that owns no business logic. It reads existing
repositories/services and folds their results into one headline summary,
owner-scoped throughout.

Performance (Step 9): the headline post/engagement/sentiment numbers all derive
from a SINGLE competitor-aggregate pass plus one competitor COUNT — we do not go
through BenchmarkService.overview()/compare(), which would run the aggregate
twice and add platform-distribution + top-term queries the dashboard never uses.
"""

from dataclasses import dataclass
from datetime import datetime

from app.application.interfaces.ai_analysis_repository import (
    AIAnalysisRepository,
)
from app.application.interfaces.benchmark_repository import (
    BenchmarkFilters,
    BenchmarkRepository,
)
from app.application.interfaces.hook_repository import (
    HookFilters,
    HookRepository,
)
from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
)
from app.application.interfaces.strategy_repository import (
    StrategyFilters,
    StrategyRepository,
)
from app.application.services.recommendation_service import RecommendationService
from app.application.services.social_account_service import SocialAccountService
from app.domain.entities.user import User


@dataclass
class DashboardSummary:
    total_competitors: int
    active_accounts: int
    total_posts: int
    analyzed_posts: int
    recommendations: int
    high_priority_recommendations: int
    hooks_generated: int
    stop_actions: int
    start_actions: int
    continue_actions: int
    average_sentiment: float
    average_engagement: float
    average_ai_confidence: float
    last_sync: datetime | None
    system_health: str


class DashboardService:
    def __init__(
        self,
        benchmarks: BenchmarkRepository,
        recommendations: RecommendationService,
        accounts: SocialAccountService,
        hooks: HookRepository,
        strategies: StrategyRepository,
        analyses: AIAnalysisRepository,
    ) -> None:
        self._benchmarks = benchmarks
        self._recommendations = recommendations
        self._accounts = accounts
        self._hooks = hooks
        self._strategies = strategies
        self._analyses = analyses

    def summary(
        self, requester: User, filters: BenchmarkFilters
    ) -> DashboardSummary:
        # ── one aggregate pass over the owner's posts + one competitor count ──
        rows = self._benchmarks.competitor_aggregates(requester.id, filters)
        total_competitors = self._benchmarks.count_competitors(requester.id)

        total_posts = sum(b.total_posts for b in rows)
        analyzed = sum(b.analyzed_posts for b in rows)
        # Engagement weighted by post volume (same formula as the benchmark
        # overview, computed here from the single aggregate we already have).
        average_engagement = (
            round(
                sum(b.avg_engagement * b.total_posts for b in rows) / total_posts,
                1,
            )
            if total_posts
            else 0.0
        )
        # Sentiment weighted by analyzed posts (the user's Phase-1 decision).
        average_sentiment = (
            round(
                sum(b.positive_pct * b.analyzed_posts for b in rows) / analyzed,
                1,
            )
            if analyzed
            else 0.0
        )

        # ── recommendations (scoped only by the competitor filter) ──
        rec_competitor = (
            filters.competitor_ids[0]
            if filters.competitor_ids and len(filters.competitor_ids) == 1
            else None
        )
        rec_stats = self._recommendations.stats(
            requester, RecommendationFilters(competitor_id=rec_competitor)
        )

        # ── hooks + strategies (reuse their stats aggregates) ──
        hook_stats = self._hooks.stats_for_owner(
            requester.id, HookFilters(competitor_id=rec_competitor)
        )
        strategy_stats = self._strategies.stats_for_owner(
            requester.id, StrategyFilters(competitor_id=rec_competitor)
        )
        average_ai_confidence = self._analyses.average_confidence_for_owner(
            requester.id
        )

        # ── active accounts + most-recent sync (one query, folded in memory) ──
        accounts = self._accounts.list_all_for_owner(requester)
        active_accounts = sum(1 for a in accounts if a.account.is_active)
        syncs = [
            a.account.last_sync
            for a in accounts
            if a.account.last_sync is not None
        ]
        last_sync = max(syncs) if syncs else None

        return DashboardSummary(
            total_competitors=total_competitors,
            active_accounts=active_accounts,
            total_posts=total_posts,
            analyzed_posts=analyzed,
            recommendations=rec_stats.total,
            high_priority_recommendations=rec_stats.high,
            hooks_generated=hook_stats.total,
            stop_actions=strategy_stats.stop,
            start_actions=strategy_stats.start,
            continue_actions=strategy_stats.continue_,
            average_sentiment=average_sentiment,
            average_engagement=average_engagement,
            average_ai_confidence=average_ai_confidence,
            last_sync=last_sync,
            system_health="Healthy" if total_competitors > 0 else "Setup",
        )
