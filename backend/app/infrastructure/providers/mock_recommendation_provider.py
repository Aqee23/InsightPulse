"""Deterministic, rule-based recommendation provider.

Compares a competitor's benchmark to peer averages and emits one recommendation
per category (9 total). No network, no API key, no cost — the default engine.
"""

from app.application.interfaces.recommendation_provider import (
    RecommendationContext,
    RecommendationDraft,
    RecommendationProvider,
)
from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory

C = RecommendationCategory


def _fmt_hour(hour: int) -> str:
    period = "AM" if hour < 12 else "PM"
    hr = hour % 12 or 12
    return f"{hr} {period}"


class MockRecommendationProvider(RecommendationProvider):
    name = "mock"

    def recommend(
        self, ctx: RecommendationContext
    ) -> list[RecommendationDraft]:
        # Confidence scales with how much analyzed data backs the advice.
        conf = round(min(0.95, 0.6 + (ctx.analyzed_posts / 60) * 0.35), 2)
        drafts: list[RecommendationDraft] = []

        def add(category, priority, title, description, reason):
            drafts.append(
                RecommendationDraft(
                    category=category,
                    priority=priority,
                    title=title,
                    description=description,
                    reason=reason,
                    confidence_score=conf,
                )
            )

        # 1) Content strategy — from competitive rank.
        if ctx.rank == 1:
            add(
                C.CONTENT_STRATEGY, Priority.LOW,
                "Maintain your content leadership",
                "You lead your tracked set — keep doubling down on what works "
                "and defend the position.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors} by engagement.",
            )
        elif ctx.rank <= max(1, ctx.total_competitors // 2):
            add(
                C.CONTENT_STRATEGY, Priority.MEDIUM,
                "Refine your content strategy to move up",
                "You're mid-pack. Study the top performer's content and adapt "
                "the highest-signal tactics.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors}.",
            )
        else:
            add(
                C.CONTENT_STRATEGY, Priority.HIGH,
                "Overhaul the content strategy",
                "You're near the bottom of the pack — a focused content reset "
                "is warranted.",
                f"Ranked #{ctx.rank} of {ctx.total_competitors} by engagement.",
            )

        # 2) Posting frequency — vs peer average.
        peer_freq = ctx.peer_avg_posting_frequency
        if peer_freq and ctx.posting_frequency_per_week < peer_freq * 0.8:
            add(
                C.POSTING_FREQUENCY, Priority.HIGH,
                "Increase your posting frequency",
                f"Aim closer to {peer_freq:.1f} posts/week to match peers.",
                f"You post {ctx.posting_frequency_per_week:.1f}/wk vs a peer "
                f"average of {peer_freq:.1f}/wk.",
            )
        elif peer_freq and ctx.posting_frequency_per_week > peer_freq * 1.5:
            add(
                C.POSTING_FREQUENCY, Priority.MEDIUM,
                "Prioritize quality over volume",
                "You post well above peers — ensure each post earns its place.",
                f"You post {ctx.posting_frequency_per_week:.1f}/wk vs peers "
                f"{peer_freq:.1f}/wk.",
            )
        else:
            add(
                C.POSTING_FREQUENCY, Priority.LOW,
                "Maintain your posting cadence",
                "Your frequency is in line with peers.",
                f"{ctx.posting_frequency_per_week:.1f} posts/week.",
            )

        # 3) Hashtags.
        missing_tags = [h for h in ctx.peer_top_hashtags if h not in ctx.top_hashtags]
        if not ctx.top_hashtags:
            add(
                C.HASHTAGS, Priority.HIGH,
                "Start using hashtags",
                "Your posts use no hashtags — add 3-5 relevant, high-reach tags.",
                "No hashtags detected across analyzed posts.",
            )
        elif missing_tags:
            add(
                C.HASHTAGS, Priority.MEDIUM,
                "Adopt high-performing hashtags",
                f"Test tags peers use well: {', '.join(missing_tags[:3])}.",
                "These tags appear in top peer content but not yours.",
            )
        else:
            add(
                C.HASHTAGS, Priority.LOW,
                "Keep your hashtag strategy",
                "Your hashtag usage aligns with what performs.",
                f"Top tags: {', '.join(ctx.top_hashtags[:3]) or 'n/a'}.",
            )

        # 4) Keywords.
        missing_kw = [k for k in ctx.peer_top_keywords if k not in ctx.top_keywords]
        if missing_kw:
            add(
                C.KEYWORDS, Priority.MEDIUM,
                "Work in high-signal keywords",
                f"Weave in themes peers lean on: {', '.join(missing_kw[:4])}.",
                "These keywords are common in top peer content but rare in yours.",
            )
        else:
            add(
                C.KEYWORDS, Priority.LOW,
                "Maintain your messaging themes",
                "Your keywords cover the key themes.",
                f"Top keywords: {', '.join(ctx.top_keywords[:4]) or 'n/a'}.",
            )

        # 5) Call-to-action.
        if not ctx.most_common_cta:
            add(
                C.CTA, Priority.HIGH,
                "Add clear calls-to-action",
                "Most posts lack a CTA — add one (shop, learn more, comment) to "
                "convert attention.",
                "No dominant CTA detected across analyzed posts.",
            )
        else:
            add(
                C.CTA, Priority.LOW,
                "Keep prompting action",
                f"Your CTA pattern (e.g. \"{ctx.most_common_cta}\") is working — "
                "vary the wording to avoid fatigue.",
                f"Most common CTA: {ctx.most_common_cta}.",
            )

        # 6) Best posting time.
        if ctx.best_posting_hour is not None:
            when = _fmt_hour(ctx.best_posting_hour)
            day = f" on {ctx.best_posting_day}" if ctx.best_posting_day else ""
            add(
                C.BEST_POSTING_TIME, Priority.MEDIUM,
                f"Post around {when}{day}",
                f"Your posts published around {when}{day} earned the most "
                "engagement — schedule key content then.",
                "Highest average engagement by publish-hour.",
            )
        else:
            add(
                C.BEST_POSTING_TIME, Priority.LOW,
                "Experiment with posting times",
                "Not enough timing signal yet — test different hours and days.",
                "Insufficient publish-time data.",
            )

        # 7) Engagement improvement.
        peer_eng = ctx.peer_avg_engagement
        if peer_eng and ctx.avg_engagement < peer_eng * 0.8:
            add(
                C.ENGAGEMENT, Priority.HIGH,
                "Boost engagement",
                "Lead with stronger hooks, ask questions, and use richer media "
                "(video/carousel).",
                f"Avg engagement {ctx.avg_engagement:,.0f} vs peers "
                f"{peer_eng:,.0f}.",
            )
        elif peer_eng and ctx.avg_engagement < peer_eng:
            add(
                C.ENGAGEMENT, Priority.MEDIUM,
                "Close the engagement gap",
                "You trail peers slightly — double down on your best-performing "
                "formats.",
                f"Avg engagement {ctx.avg_engagement:,.0f} vs peers "
                f"{peer_eng:,.0f}.",
            )
        else:
            add(
                C.ENGAGEMENT, Priority.LOW,
                "Sustain strong engagement",
                "Your engagement meets or beats peers — keep the momentum.",
                f"Avg engagement {ctx.avg_engagement:,.0f}.",
            )

        # 8) Content mix.
        if ctx.most_common_content_type:
            add(
                C.CONTENT_MIX, Priority.MEDIUM,
                "Diversify your content mix",
                f"Content skews toward '{ctx.most_common_content_type}'. Mix in "
                "educational, community and promotional posts.",
                f"Most common content type: {ctx.most_common_content_type}.",
            )
        else:
            add(
                C.CONTENT_MIX, Priority.MEDIUM,
                "Establish a deliberate content mix",
                "Plan a balance of educational, entertaining and promotional "
                "posts.",
                "No dominant content type detected.",
            )

        # 9) Sentiment improvement.
        if ctx.positive_pct < 60 or ctx.negative_pct > 20:
            add(
                C.SENTIMENT, Priority.HIGH,
                "Improve audience sentiment",
                "Lean into positive, community-first messaging and address "
                "recurring negatives.",
                f"Positive {ctx.positive_pct}% / negative {ctx.negative_pct}%.",
            )
        elif ctx.positive_pct < ctx.peer_best_sentiment_pct:
            add(
                C.SENTIMENT, Priority.MEDIUM,
                "Match the best sentiment in your set",
                "Study the most positively-received competitor and adapt tone.",
                f"Positive {ctx.positive_pct}% vs best {ctx.peer_best_sentiment_pct}%.",
            )
        else:
            add(
                C.SENTIMENT, Priority.LOW,
                "Maintain positive sentiment",
                "Your sentiment is strong — keep the tone consistent.",
                f"Positive sentiment {ctx.positive_pct}%.",
            )

        return drafts
