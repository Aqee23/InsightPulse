"""OpenAI-backed AI-analysis provider.

Calls the OpenAI Chat Completions API in JSON mode and parses the response into
an ``AnalysisResult``. Only used when an API key is configured; the analysis
pipeline treats it identically to the mock provider. The prompt lives in
``ai_prompts`` (Step 4) so it can evolve independently.
"""

import httpx

from app.application.interfaces.ai_provider import (
    AIProvider,
    AnalysisInput,
    AnalysisResult,
)
from app.infrastructure.providers.ai_prompts import build_messages
from app.infrastructure.providers.ai_schema import LLMAnalysisSchema


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        timeout: float = 30.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def analyze(self, content: AnalysisInput) -> AnalysisResult:
        response = httpx.post(
            f"{self._base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self._model,
                "messages": build_messages(content),
                "response_format": {"type": "json_object"},
                "temperature": 0.2,
            },
            timeout=self._timeout,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        return self._parse(text)

    @staticmethod
    def _parse(text: str) -> AnalysisResult:
        # Strict validation of untrusted model output; raises on any violation.
        return LLMAnalysisSchema.model_validate_json(text).to_result()
