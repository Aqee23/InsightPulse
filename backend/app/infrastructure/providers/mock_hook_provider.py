"""Deterministic, rule-based hook provider.

Turns a competitor's benchmark context + recommendations into one hook per
type (10 total). No network, no API key, no cost — the default engine.
"""

from app.application.interfaces.hook_provider import (
    HookContext,
    HookDraft,
    HookProvider,
    HookSourceRecommendation,
)
from app.domain.entities.hook_type import HookType as H
from app.domain.entities.tone import Tone as T


class MockHookProvider(HookProvider):
    name = "mock"

    def generate(self, ctx: HookContext) -> list[HookDraft]:
        conf = round(min(0.95, 0.6 + (ctx.analyzed_posts / 60) * 0.35), 2)
        name = ctx.competitor_name
        tag = ctx.top_hashtags[0] if ctx.top_hashtags else None
        kw = ctx.top_keywords[0] if ctx.top_keywords else None
        ctype = ctx.most_common_content_type or "content"
        cta = ctx.most_common_cta
        when = self._best_time(ctx)
        platform = ctx.platforms[0] if ctx.platforms else "social"

        drafts: list[HookDraft] = []

        def add(hook_type, tone, title, hook, reason, *, delta=0.0, rec_id=None):
            drafts.append(
                HookDraft(
                    hook_type=hook_type,
                    tone=tone,
                    title=title,
                    hook=hook,
                    reason=reason,
                    confidence_score=round(max(0.5, min(0.95, conf + delta)), 2),
                    recommendation_id=rec_id,
                )
            )

        # 1) Statistic — grounded in a real number.
        add(
            H.STATISTIC, T.PROFESSIONAL,
            "Lead with the numbers",
            f"{name} averages {ctx.avg_engagement:,.0f} engagements per post — "
            "here's the playbook behind it.",
            "Grounded in average engagement across analyzed posts.",
            delta=0.03,
        )

        # 2) Problem — cite a recommendation when we have one.
        prob = self._rec_for(
            ctx, ("engagement", "sentiment", "posting_frequency", "content_strategy")
        )
        add(
            H.PROBLEM, T.PROFESSIONAL,
            "Name the pain",
            f"Posting {ctype} but not seeing results? Here's what {name}'s data "
            "reveals.",
            (
                f"Based on the recommendation: {prob.title}."
                if prob
                else f"Positive sentiment sits at {ctx.positive_pct:.0f}% — "
                "room to convert attention."
            ),
            rec_id=(prob.id if prob else None),
        )

        # 3) FOMO — trending signal.
        add(
            H.FOMO, T.BOLD,
            "Fear of missing out",
            (
                f"Everyone in your niche is leaning into {tag} — don't get left "
                "behind."
                if tag
                else f"Your competitors are pulling ahead on {platform} — time "
                "to move."
            ),
            "Trending signal among peer content." if tag else
            "Competitive pressure from peer activity.",
            delta=-0.03,
        )

        # 4) Question — open a loop.
        add(
            H.QUESTION, T.FRIENDLY,
            "Open with a question",
            f"What if your {ctype} performed like {name}'s best posts?",
            "Anchored on the most common high-performing content type.",
        )

        # 5) Story.
        add(
            H.STORY, T.FRIENDLY,
            "Tell a story",
            f"How {name} turned {ctype} into their most-watched format.",
            "Framed around the dominant content type.",
        )

        # 6) Curiosity — timing angle.
        add(
            H.CURIOSITY, T.PLAYFUL,
            "Spark curiosity",
            (
                f"The {when} posting trick most brands overlook."
                if when
                else f"The one thing {name} does that most brands overlook."
            ),
            "Derived from the best-performing posting time." if when else
            "Curiosity angle from competitive data.",
            delta=-0.03,
        )

        # 7) Educational — keyword led.
        add(
            H.EDUCATIONAL, T.PROFESSIONAL,
            "Teach something",
            (
                f'3 things {name}\'s top posts do with "{kw}".'
                if kw
                else f"3 lessons from {name}'s best-performing posts."
            ),
            "Built from top keywords." if kw else
            "Built from top-performing content.",
        )

        # 8) Authority — competitive rank.
        add(
            H.AUTHORITY, T.LUXURY,
            "Claim authority",
            (
                f"Why {name} leads its category — and how to apply it."
                if ctx.rank == 1
                else f"What the #{ctx.rank} brand in your space does differently."
            ),
            f"Competitive rank #{ctx.rank} of {ctx.total_competitors}.",
        )

        # 9) Emotional — sentiment.
        add(
            H.EMOTIONAL, T.FRIENDLY,
            "Make them feel it",
            f"Your audience can feel the difference — {ctx.positive_pct:.0f}% of "
            f"{name}'s mentions are positive.",
            f"Positive sentiment at {ctx.positive_pct:.0f}%.",
        )

        # 10) Benefit — cite a CTA/content recommendation when we have one.
        ben = self._rec_for(ctx, ("cta", "content_strategy", "content_mix"))
        add(
            H.BENEFIT, T.BOLD,
            "Lead with the benefit",
            (
                f'Turn {ctype} into more reach with a sharper CTA like "{cta}".'
                if cta
                else f"Turn {ctype} into more reach with a clear next step for "
                "your audience."
            ),
            (
                f"Based on the recommendation: {ben.title}."
                if ben
                else "Derived from the dominant content type and CTA pattern."
            ),
            delta=0.03,
            rec_id=(ben.id if ben else None),
        )

        return drafts

    # ── helpers ───────────────────────────────────────────────────────────
    @staticmethod
    def _fmt_hour(hour: int) -> str:
        period = "AM" if hour < 12 else "PM"
        hr = hour % 12 or 12
        return f"{hr} {period}"

    def _best_time(self, ctx: HookContext) -> str | None:
        if ctx.best_posting_hour is None:
            return None
        when = self._fmt_hour(ctx.best_posting_hour)
        return f"{when} {ctx.best_posting_day}" if ctx.best_posting_day else when

    @staticmethod
    def _rec_for(
        ctx: HookContext, categories: tuple[str, ...]
    ) -> HookSourceRecommendation | None:
        for cat in categories:
            for r in ctx.recommendations:
                if r.category == cat:
                    return r
        return None
