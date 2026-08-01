"""Deterministic, rule-based strategy provider.

Classifies each of the 9 categories as stop / start / continue from the
competitor's benchmark context, linking the recommendation/hook it was derived
from. No network, no API key, no cost — the default engine.
"""

from app.application.interfaces.strategy_provider import (
    StrategyContext,
    StrategyDraft,
    StrategyProvider,
)
from app.domain.entities.strategy_category import StrategyCategory as C
from app.domain.entities.strategy_type import StrategyType as S


class MockStrategyProvider(StrategyProvider):
    name = "mock"

    def generate(self, ctx: StrategyContext) -> list[StrategyDraft]:
        conf = round(min(0.95, 0.6 + (ctx.analyzed_posts / 60) * 0.35), 2)
        hook_id = ctx.hooks[0].id if ctx.hooks else None
        drafts: list[StrategyDraft] = []

        def add(category, stype, title, description, reason, *, delta=0.0,
                rec=None, hook=None):
            drafts.append(
                StrategyDraft(
                    category=category,
                    strategy_type=stype,
                    title=title,
                    description=description,
                    reason=reason,
                    confidence_score=round(max(0.5, min(0.95, conf + delta)), 2),
                    recommendation_id=rec,
                    hook_id=hook,
                )
            )

        def rid(*cats: str) -> int | None:
            r = self._rec_for(ctx, cats)
            return r.id if r else None

        # 1) Engagement.
        pe = ctx.peer_avg_engagement
        if pe and ctx.avg_engagement < pe * 0.8:
            add(C.ENGAGEMENT, S.STOP, "Stop posting low-engagement content",
                "Your engagement trails peers — cut formats that aren't landing "
                "and lead with stronger hooks.",
                f"Avg engagement {ctx.avg_engagement:,.0f} vs peers {pe:,.0f}.",
                rec=rid("engagement"), hook=hook_id)
        elif pe and ctx.avg_engagement >= pe:
            add(C.ENGAGEMENT, S.CONTINUE, "Continue your high-performing content",
                "Your engagement meets or beats peers — keep doing what works.",
                f"Avg engagement {ctx.avg_engagement:,.0f} vs peers {pe:,.0f}.",
                delta=0.03, rec=rid("engagement"))
        else:
            add(C.ENGAGEMENT, S.START, "Start using video-first content",
                "Lift engagement with richer media (short-form video, carousels) "
                "and stronger hooks.",
                "Engagement is close to peers but has room to grow.",
                delta=-0.03, rec=rid("engagement"), hook=hook_id)

        # 2) Content mix.
        ct = (ctx.most_common_content_type or "").lower()
        if ct == "promotional":
            add(C.CONTENT_MIX, S.STOP, "Stop overusing promotional posts",
                "Your mix skews promotional — rebalance toward educational and "
                "community content.",
                f"Most common content type: {ctx.most_common_content_type}.",
                rec=rid("content_mix"))
        elif ct in ("educational", "community", "informational"):
            add(C.CONTENT_MIX, S.CONTINUE, "Continue your balanced content mix",
                "Your content leans into value-driven formats — keep it up.",
                f"Most common content type: {ctx.most_common_content_type}.",
                delta=0.03, rec=rid("content_mix"))
        else:
            add(C.CONTENT_MIX, S.START, "Start a deliberate content mix",
                "Plan a balance of educational, entertaining and promotional "
                "posts.",
                "No dominant, deliberate content mix detected.",
                delta=-0.03, rec=rid("content_mix"))

        # 3) Content strategy — from competitive rank.
        if ctx.rank == 1:
            add(C.CONTENT, S.CONTINUE, "Continue your content leadership",
                "You lead your set — keep doubling down and defend the position.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors} by engagement.",
                delta=0.03, rec=rid("content_strategy"), hook=hook_id)
        elif ctx.rank <= max(1, ctx.total_competitors // 2):
            add(C.CONTENT, S.START, "Start adopting the top performer's tactics",
                "You're mid-pack — study the leader's content and adapt the "
                "highest-signal tactics.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors}.",
                delta=-0.03, rec=rid("content_strategy"))
        else:
            add(C.CONTENT, S.STOP, "Stop the current content approach",
                "You're near the bottom — a focused content reset is warranted.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors} by engagement.",
                rec=rid("content_strategy"))

        # 4) Posting frequency.
        pf = ctx.peer_avg_posting_frequency
        if pf and ctx.posting_frequency_per_week < pf * 0.8:
            add(C.POSTING_FREQUENCY, S.START, "Start posting more frequently",
                f"Aim closer to {pf:.1f} posts/week to match peers.",
                f"You post {ctx.posting_frequency_per_week:.1f}/wk vs peers "
                f"{pf:.1f}/wk.",
                delta=-0.03, rec=rid("posting_frequency"))
        elif pf and ctx.posting_frequency_per_week > pf * 1.5:
            add(C.POSTING_FREQUENCY, S.STOP, "Stop over-posting",
                "You post well above peers — prioritize quality so each post "
                "earns its place.",
                f"You post {ctx.posting_frequency_per_week:.1f}/wk vs peers "
                f"{pf:.1f}/wk.",
                rec=rid("posting_frequency"))
        else:
            add(C.POSTING_FREQUENCY, S.CONTINUE, "Continue your posting cadence",
                "Your frequency is in line with peers.",
                f"{ctx.posting_frequency_per_week:.1f} posts/week.",
                delta=0.03, rec=rid("posting_frequency"))

        # 5) Timing.
        if ctx.best_posting_hour is not None:
            when = self._fmt_hour(ctx.best_posting_hour) + (
                f" {ctx.best_posting_day}" if ctx.best_posting_day else ""
            )
            add(C.TIMING, S.CONTINUE, f"Continue posting around {when}",
                f"Posts around {when} earn the most engagement — keep scheduling "
                "key content then.",
                "Highest average engagement by publish time.",
                delta=0.03, rec=rid("best_posting_time"))
        else:
            add(C.TIMING, S.START, "Start testing posting times",
                "Not enough timing signal yet — experiment with different hours "
                "and days.",
                "Insufficient publish-time data.",
                delta=-0.03, rec=rid("best_posting_time"))

        # 6) Call-to-action.
        if not ctx.most_common_cta:
            add(C.CTA, S.STOP, "Stop leaving posts without a CTA",
                "Most posts lack a call-to-action — add clear next steps "
                "(shop, learn more, comment).",
                "No dominant CTA detected.",
                rec=rid("cta"))
        else:
            add(C.CTA, S.CONTINUE, "Continue prompting action",
                f'Your CTA pattern (e.g. "{ctx.most_common_cta}") is working — '
                "vary the wording to avoid fatigue.",
                f"Most common CTA: {ctx.most_common_cta}.",
                delta=0.03, rec=rid("cta"))

        # 7) Hashtags.
        missing_tags = [h for h in ctx.peer_top_hashtags if h not in ctx.top_hashtags]
        if not ctx.top_hashtags:
            add(C.HASHTAGS, S.START, "Start using hashtags",
                "Your posts use no hashtags — add 3-5 relevant, high-reach tags.",
                "No hashtags detected.",
                delta=-0.03, rec=rid("hashtags"))
        elif missing_tags:
            add(C.HASHTAGS, S.START, "Start adopting high-performing hashtags",
                f"Test tags peers use well: {', '.join(missing_tags[:3])}.",
                "These tags appear in top peer content but not yours.",
                delta=-0.03, rec=rid("hashtags"))
        else:
            add(C.HASHTAGS, S.CONTINUE, "Continue your high-performing hashtags",
                f"Your hashtags align with what performs: "
                f"{', '.join(ctx.top_hashtags[:3])}.",
                "Hashtag usage matches top-performing patterns.",
                delta=0.03, rec=rid("hashtags"))

        # 8) Keywords.
        missing_kw = [k for k in ctx.peer_top_keywords if k not in ctx.top_keywords]
        if missing_kw:
            add(C.KEYWORDS, S.START, "Start weaving in high-signal keywords",
                f"Work in themes peers lean on: {', '.join(missing_kw[:4])}.",
                "These keywords are common in top peer content but rare in yours.",
                delta=-0.03, rec=rid("keywords"))
        else:
            add(C.KEYWORDS, S.CONTINUE, "Continue your messaging themes",
                f"Your keywords cover the key themes: "
                f"{', '.join(ctx.top_keywords[:4]) or 'n/a'}.",
                "Keyword coverage matches peers.",
                delta=0.03, rec=rid("keywords"))

        # 9) Audience (sentiment).
        if ctx.positive_pct < 60 or ctx.negative_pct > 20:
            add(C.AUDIENCE, S.STOP, "Stop negative-leaning messaging",
                "Lean into positive, community-first messaging and address "
                "recurring negatives.",
                f"Positive {ctx.positive_pct:.0f}% / negative "
                f"{ctx.negative_pct:.0f}%.",
                rec=rid("sentiment"))
        elif ctx.peer_best_sentiment_pct and ctx.positive_pct < ctx.peer_best_sentiment_pct:
            add(C.AUDIENCE, S.START, "Start matching the best sentiment in your set",
                "Study the most positively-received competitor and adapt tone.",
                f"Positive {ctx.positive_pct:.0f}% vs best "
                f"{ctx.peer_best_sentiment_pct:.0f}%.",
                delta=-0.03, rec=rid("sentiment"))
        else:
            add(C.AUDIENCE, S.CONTINUE, "Continue your positive messaging",
                "Your sentiment is strong — keep the tone consistent.",
                f"Positive sentiment {ctx.positive_pct:.0f}%.",
                delta=0.03, rec=rid("sentiment"))

        return drafts

    # ── helpers ───────────────────────────────────────────────────────────
    @staticmethod
    def _fmt_hour(hour: int) -> str:
        period = "AM" if hour < 12 else "PM"
        hr = hour % 12 or 12
        return f"{hr} {period}"

    @staticmethod
    def _rec_for(ctx: StrategyContext, categories: tuple[str, ...]):
        for cat in categories:
            for r in ctx.recommendations:
                if r.category == cat:
                    return r
        return None
