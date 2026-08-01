"""OpenAI-backed hook provider.

Sends the competitor's benchmark + recommendation context to the OpenAI Chat
Completions API and parses a JSON array of hooks. Only used when a key is
configured; the pipeline treats it identically to the mock.
"""

import json

import httpx

from app.application.interfaces.hook_provider import (
    HookContext,
    HookDraft,
    HookProvider,
)
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone

_HOOK_TYPES = ", ".join(h.value for h in HookType)
_TONES = ", ".join(t.value for t in Tone)

_SYSTEM_PROMPT = (
    "You are a social-media copywriter. Given one competitor's metrics and "
    "recommendations, write marketing hooks. Respond with ONLY a JSON object of "
    'the form {"hooks": [ ... ]}, where each item has keys: '
    f'"hook_type" (one of: {_HOOK_TYPES}), '
    f'"tone" (one of: {_TONES}), '
    '"title" (short label), "hook" (the copy), '
    '"reason" (cite the metric or recommendation), '
    '"confidence_score" (0..1), '
    '"recommendation_id" (integer id from the provided recommendations, or null). '
    "Produce at most one hook per hook_type."
)


class OpenAIHookProvider(HookProvider):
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

    def _user_message(self, ctx: HookContext) -> str:
        recs = (
            "; ".join(
                f"[{r.id}] {r.category}: {r.title}" for r in ctx.recommendations
            )
            or "none"
        )
        return (
            f"Competitor: {ctx.competitor_name} (rank {ctx.rank} of "
            f"{ctx.total_competitors})\n"
            f"Posts: {ctx.total_posts} (analyzed {ctx.analyzed_posts})\n"
            f"Avg engagement: {ctx.avg_engagement}\n"
            f"Sentiment: positive {ctx.positive_pct}%, neutral "
            f"{ctx.neutral_pct}%, negative {ctx.negative_pct}%\n"
            f"Posting frequency: {ctx.posting_frequency_per_week}/wk\n"
            f"Most common content type: {ctx.most_common_content_type}\n"
            f"Most common CTA: {ctx.most_common_cta}\n"
            f"Top hashtags: {ctx.top_hashtags}\n"
            f"Top keywords: {ctx.top_keywords}\n"
            f"Best posting hour: {ctx.best_posting_hour}, day: "
            f"{ctx.best_posting_day}\n"
            f"Platforms: {ctx.platforms}\n"
            f"Recommendations: {recs}"
        )

    def generate(self, ctx: HookContext) -> list[HookDraft]:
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
                "temperature": 0.7,
            },
            timeout=self._timeout,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        return self._parse(text)

    @staticmethod
    def _parse(text: str) -> list[HookDraft]:
        data = json.loads(text)
        items = data.get("hooks", []) if isinstance(data, dict) else data
        drafts: list[HookDraft] = []
        for item in items:
            rec_id = item.get("recommendation_id")
            drafts.append(
                HookDraft(
                    hook_type=HookType(str(item["hook_type"]).lower()),
                    tone=Tone(str(item["tone"]).lower()),
                    title=str(item["title"]),
                    hook=str(item["hook"]),
                    reason=str(item.get("reason", "")),
                    confidence_score=max(
                        0.0, min(1.0, float(item.get("confidence_score", 0.5)))
                    ),
                    recommendation_id=(
                        int(rec_id) if rec_id not in (None, "") else None
                    ),
                )
            )
        return drafts
