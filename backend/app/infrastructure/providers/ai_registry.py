"""Factory that selects the active AI provider from settings.

Swap the wiring here (or set AI_PROVIDER / OPENAI_API_KEY) to change providers;
nothing else in the app needs to change.
"""

from app.application.interfaces.ai_provider import AIProvider
from app.core.config import settings
from app.infrastructure.providers.mock_ai_provider import MockAIProvider
from app.infrastructure.providers.openai_ai_provider import OpenAIProvider


def _openai() -> OpenAIProvider:
    return OpenAIProvider(
        api_key=settings.OPENAI_API_KEY or "",
        model=settings.OPENAI_MODEL,
        base_url=settings.OPENAI_BASE_URL,
    )


def get_ai_provider() -> AIProvider:
    """Return the active provider based on AI_PROVIDER / OPENAI_API_KEY."""
    mode = settings.AI_PROVIDER.lower()
    if mode == "mock":
        return MockAIProvider()
    if mode == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "AI_PROVIDER=openai requires OPENAI_API_KEY to be set"
            )
        return _openai()
    # "auto" (default): OpenAI when a key is present, otherwise mock.
    if settings.OPENAI_API_KEY:
        return _openai()
    return MockAIProvider()
