"""OpenAI-backed recommendation provider.

Sends the competitor's benchmark context to the OpenAI Chat Completions API and
parses a JSON array of recommendations. Only used when a key is configured; the
pipeline treats it identically to the mock. Prompt refined in Step 3.
"""

import json

import httpx

from app.application.interfaces.recommendation_provider import (
    RecommendationContext,
    RecommendationDraft,
    RecommendationProvider,
)
from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory

_CATEGORIES = ", ".join(c.value for c in RecommendationCategory)

_SYSTEM_PROMPT = (
    "You are a social-media strategy analyst. Given one competitor's metrics "
    "versus peer averages, produce actionable recommendations. Respond with "
    'ONLY a JSON object of the form {"recommendations": [ ... ]}, where each '
    "item has keys: "
    f'"category" (one of: {_CATEGORIES}), '
    '"priority" (one of: low, medium, high), '
    '"title" (short), "description" (1-2 sentences), '
    '"reason" (cite the metric), '
    '"confidence_score" (0..1). Produce at most one item per category.'
)


class OpenAIRecommendationProvider(RecommendationProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        timeout: float = 60.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def _user_message(self, ctx: RecommendationContext) -> str:
        return (
            f"Competitor: {ctx.competitor_name} (rank {ctx.rank} of "
            f"{ctx.total_competitors})\n"
            f"Posts: {ctx.total_posts} (analyzed {ctx.analyzed_posts})\n"
            f"Avg engagement: {ctx.avg_engagement} (peer avg "
            f"{ctx.peer_avg_engagement})\n"
            f"Sentiment: positive {ctx.positive_pct}%, neutral "
            f"{ctx.neutral_pct}%, negative {ctx.negative_pct}% "
            f"(best peer positive {ctx.peer_best_sentiment_pct}%)\n"
            f"Posting frequency: {ctx.posting_frequency_per_week}/wk (peer avg "
            f"{ctx.peer_avg_posting_frequency}/wk)\n"
            f"Most common content type: {ctx.most_common_content_type}\n"
            f"Most common CTA: {ctx.most_common_cta}\n"
            f"Top hashtags: {ctx.top_hashtags} (peers {ctx.peer_top_hashtags})\n"
            f"Top keywords: {ctx.top_keywords} (peers {ctx.peer_top_keywords})\n"
            f"Best posting hour: {ctx.best_posting_hour}, day: "
            f"{ctx.best_posting_day}\n"
            f"Platforms: {ctx.platforms}"
        )

    def recommend(
        self, ctx: RecommendationContext
    ) -> list[RecommendationDraft]:
        response = httpx.post(
            f"{self._base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": self._user_message(ctx)},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.3,
            },
            timeout=self._timeout,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        return self._parse(text)

    @staticmethod
    def _parse(text: str) -> list[RecommendationDraft]:
        data = json.loads(text)
        items = data.get("recommendations", []) if isinstance(data, dict) else data
        drafts: list[RecommendationDraft] = []
        for item in items:
            drafts.append(
                RecommendationDraft(
                    category=RecommendationCategory(
                        str(item["category"]).lower()
                    ),
                    priority=Priority(str(item["priority"]).lower()),
                    title=str(item["title"]),
                    description=str(item.get("description", "")),
                    reason=str(item.get("reason", "")),
                    confidence_score=max(
                        0.0, min(1.0, float(item.get("confidence_score", 0.5)))
                    ),
                )
            )
        return drafts
