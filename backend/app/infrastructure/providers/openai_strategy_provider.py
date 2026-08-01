"""OpenAI-backed strategy provider.

Sends the competitor's benchmark + recommendation + hook context to the OpenAI
Chat Completions API and parses a JSON array of Stop/Start/Continue strategies.
Only used when a key is configured; the pipeline treats it identically to mock.
"""

import json

import httpx

from app.application.interfaces.strategy_provider import (
    StrategyContext,
    StrategyDraft,
    StrategyProvider,
)
from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_type import StrategyType

_CATEGORIES = ", ".join(c.value for c in StrategyCategory)
_TYPES = ", ".join(t.value for t in StrategyType)

_SYSTEM_PROMPT = (
    "You are a social-media strategist. Given one competitor's metrics, "
    "recommendations and hooks, produce Stop/Start/Continue strategies. Respond "
    'with ONLY a JSON object of the form {"strategies": [ ... ]}, where each item '
    "has keys: "
    f'"category" (one of: {_CATEGORIES}), '
    f'"strategy_type" (one of: {_TYPES}), '
    '"title" (short), "description" (1-2 sentences), '
    '"reason" (cite the metric or source), '
    '"confidence_score" (0..1), '
    '"recommendation_id" (integer id or null), '
    '"hook_id" (integer id or null). '
    "Produce at most one strategy per category."
)


class OpenAIStrategyProvider(StrategyProvider):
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

    def _user_message(self, ctx: StrategyContext) -> str:
        recs = (
            "; ".join(
                f"[{r.id}] {r.category}: {r.title}" for r in ctx.recommendations
            )
            or "none"
        )
        hooks = (
            "; ".join(f"[{h.id}] {h.hook_type}: {h.title}" for h in ctx.hooks)
            or "none"
        )
        return (
            f"Competitor: {ctx.competitor_name} (rank {ctx.rank} of "
            f"{ctx.total_competitors})\n"
            f"Posts: {ctx.total_posts} (analyzed {ctx.analyzed_posts})\n"
            f"Avg engagement: {ctx.avg_engagement} (peer avg "
            f"{ctx.peer_avg_engagement})\n"
            f"Sentiment: positive {ctx.positive_pct}%, neutral "
            f"{ctx.neutral_pct}%, negative {ctx.negative_pct}%\n"
            f"Posting frequency: {ctx.posting_frequency_per_week}/wk (peer avg "
            f"{ctx.peer_avg_posting_frequency}/wk)\n"
            f"Most common content type: {ctx.most_common_content_type}\n"
            f"Most common CTA: {ctx.most_common_cta}\n"
            f"Top hashtags: {ctx.top_hashtags} (peers {ctx.peer_top_hashtags})\n"
            f"Top keywords: {ctx.top_keywords} (peers {ctx.peer_top_keywords})\n"
            f"Best posting hour: {ctx.best_posting_hour}, day: "
            f"{ctx.best_posting_day}\n"
            f"Recommendations: {recs}\n"
            f"Hooks: {hooks}"
        )

    def generate(self, ctx: StrategyContext) -> list[StrategyDraft]:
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
    def _parse(text: str) -> list[StrategyDraft]:
        data = json.loads(text)
        items = data.get("strategies", []) if isinstance(data, dict) else data
        drafts: list[StrategyDraft] = []
        for item in items:
            rec_id = item.get("recommendation_id")
            hook_id = item.get("hook_id")
            drafts.append(
                StrategyDraft(
                    category=StrategyCategory(str(item["category"]).lower()),
                    strategy_type=StrategyType(
                        str(item["strategy_type"]).lower()
                    ),
                    title=str(item["title"]),
                    description=str(item.get("description", "")),
                    reason=str(item.get("reason", "")),
                    confidence_score=max(
                        0.0, min(1.0, float(item.get("confidence_score", 0.5)))
                    ),
                    recommendation_id=(
                        int(rec_id) if rec_id not in (None, "") else None
                    ),
                    hook_id=(int(hook_id) if hook_id not in (None, "") else None),
                )
            )
        return drafts
