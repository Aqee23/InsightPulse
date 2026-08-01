"""AI content-analysis use cases (the pipeline).

Post → AnalysisInput → provider.analyze() → validate → AIAnalysis (upsert).
Ownership is enforced through the competitor, like the rest of the app.
"""

from collections.abc import Callable
from dataclasses import dataclass

from app.application.interfaces.ai_analysis_repository import (
    AIAnalysisRepository,
    AIAnalysisWithContext,
)
from app.application.interfaces.ai_provider import (
    AIProvider,
    AnalysisInput,
    AnalysisResult,
)
from app.application.interfaces.post_repository import (
    PostRepository,
    PostWithContext,
)
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.ai_analysis import AIAnalysis
from app.domain.entities.user import User
from app.domain.exceptions import (
    AnalysisAlreadyExistsError,
    AnalysisFailedError,
    AnalysisNotFoundError,
    CompetitorNotFoundError,
    PostNotFoundError,
)
from app.infrastructure.providers import get_ai_provider

# Upper bound on how many posts one batch run will consider.
BATCH_LIMIT = 500


@dataclass
class BatchResult:
    total: int
    analyzed: int
    skipped: int
    failed: int


class AnalysisService:
    def __init__(
        self,
        analyses: AIAnalysisRepository,
        posts: PostRepository,
        competitors: CompetitorService,
        provider_factory: Callable[[], AIProvider] = get_ai_provider,
    ) -> None:
        self._analyses = analyses
        self._posts = posts
        self._competitors = competitors
        self._provider_factory = provider_factory

    # ── ownership ────────────────────────────────────────────────────────
    def _owned_post(self, requester: User, post_id: int) -> PostWithContext:
        ctx = self._posts.get_with_context(post_id)
        if ctx is None:
            raise PostNotFoundError()
        try:
            self._competitors.get_for(requester, ctx.competitor_id)
        except CompetitorNotFoundError:
            raise PostNotFoundError() from None
        return ctx

    # ── pipeline core ─────────────────────────────────────────────────────
    def _analyze(self, ctx: PostWithContext) -> AnalysisResult:
        provider = self._provider_factory()
        payload = AnalysisInput(
            caption=ctx.post.caption,
            platform=ctx.platform.value,
            media_type=ctx.post.media_type.value,
            likes=ctx.post.likes,
            comments=ctx.post.comments,
            shares=ctx.post.shares,
            views=ctx.post.views,
        )
        try:
            result = provider.analyze(payload)
        except Exception as exc:  # network, JSON, enum coercion, etc.
            raise AnalysisFailedError(f"AI provider failed: {exc}") from exc
        return self._validate(result)

    @staticmethod
    def _validate(result: AnalysisResult) -> AnalysisResult:
        result.confidence_score = max(0.0, min(1.0, float(result.confidence_score)))
        if not result.summary or not result.summary.strip():
            result.summary = "No summary available."
        result.hashtags = list(result.hashtags)[:20]
        result.keywords = list(result.keywords)[:15]
        return result

    @staticmethod
    def _to_entity(
        post_id: int, result: AnalysisResult, existing_id: int | None = None
    ) -> AIAnalysis:
        return AIAnalysis(
            id=existing_id,
            post_id=post_id,
            sentiment=result.sentiment,
            tone=result.tone,
            content_type=result.content_type,
            language=result.language,
            hashtags=result.hashtags,
            keywords=result.keywords,
            cta=result.cta,
            engagement_prediction=result.engagement_prediction,
            summary=result.summary,
            confidence_score=result.confidence_score,
        )

    # ── use cases ──────────────────────────────────────────────────────────
    def run(
        self, requester: User, post_id: int, *, force: bool = False
    ) -> AIAnalysisWithContext:
        ctx = self._owned_post(requester, post_id)
        existing = self._analyses.get_by_post_id(post_id)
        if existing is not None and not force:
            raise AnalysisAlreadyExistsError()
        result = self._analyze(ctx)
        saved = self._analyses.upsert(
            self._to_entity(post_id, result, existing.id if existing else None)
        )
        return self._with_context(saved, ctx)

    def get_for(self, requester: User, post_id: int) -> AIAnalysisWithContext:
        ctx = self._owned_post(requester, post_id)
        analysis = self._analyses.get_by_post_id(post_id)
        if analysis is None:
            raise AnalysisNotFoundError()
        return self._with_context(analysis, ctx)

    def run_all(self, requester: User, competitor_id: int) -> BatchResult:
        # Ownership of the competitor (404 if not owned).
        self._competitors.get_for(requester, competitor_id)
        posts, _ = self._posts.list_posts(
            owner_id=requester.id,
            competitor_id=competitor_id,
            page=1,
            page_size=BATCH_LIMIT,
        )
        analyzed = skipped = failed = 0
        for ctx in posts:
            if self._analyses.get_by_post_id(ctx.post.id) is not None:
                skipped += 1
                continue
            try:
                result = self._analyze(ctx)
            except AnalysisFailedError:
                failed += 1
                continue
            self._analyses.upsert(self._to_entity(ctx.post.id, result))
            analyzed += 1
        return BatchResult(
            total=len(posts), analyzed=analyzed, skipped=skipped, failed=failed
        )

    def list_history(
        self, requester: User, *, page: int, page_size: int
    ) -> tuple[list[AIAnalysisWithContext], int]:
        return self._analyses.list_for_owner(
            requester.id, page=page, page_size=page_size
        )

    @staticmethod
    def _with_context(
        analysis: AIAnalysis, ctx: PostWithContext
    ) -> AIAnalysisWithContext:
        return AIAnalysisWithContext(
            analysis=analysis,
            post_caption=ctx.post.caption,
            platform=ctx.platform,
            username=ctx.username,
            competitor_id=ctx.competitor_id,
            competitor_name=ctx.competitor_name,
            social_account_id=ctx.post.social_account_id,
        )
