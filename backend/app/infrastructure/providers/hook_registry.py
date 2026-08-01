"""Factory selecting the active hook provider from settings.

Reuses the Module 7 AI settings (AI_PROVIDER / OPENAI_API_KEY). Mock by default.
"""

from app.application.interfaces.hook_provider import HookProvider
from app.core.config import settings
from app.infrastructure.providers.mock_hook_provider import MockHookProvider
from app.infrastructure.providers.openai_hook_provider import (
    OpenAIHookProvider,
)


def _openai() -> OpenAIHookProvider:
    return OpenAIHookProvider(
        api_key=settings.OPENAI_API_KEY or "",
        model=settings.OPENAI_MODEL,
        base_url=settings.OPENAI_BASE_URL,
    )


def get_hook_provider() -> HookProvider:
    """Return the active provider based on AI_PROVIDER / OPENAI_API_KEY."""
    mode = settings.AI_PROVIDER.lower()
    if mode == "mock":
        return MockHookProvider()
    if mode == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "AI_PROVIDER=openai requires OPENAI_API_KEY to be set"
            )
        return _openai()
    # "auto" (default): OpenAI when a key is present, otherwise mock.
    if settings.OPENAI_API_KEY:
        return _openai()
    return MockHookProvider()
