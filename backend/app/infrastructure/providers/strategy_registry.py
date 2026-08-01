"""Factory selecting the active strategy provider from settings.

Reuses the Module 7 AI settings (AI_PROVIDER / OPENAI_API_KEY). Mock by default.
"""

from app.application.interfaces.strategy_provider import StrategyProvider
from app.core.config import settings
from app.infrastructure.providers.mock_strategy_provider import (
    MockStrategyProvider,
)
from app.infrastructure.providers.openai_strategy_provider import (
    OpenAIStrategyProvider,
)


def _openai() -> OpenAIStrategyProvider:
    return OpenAIStrategyProvider(
        api_key=settings.OPENAI_API_KEY or "",
        model=settings.OPENAI_MODEL,
        base_url=settings.OPENAI_BASE_URL,
    )


def get_strategy_provider() -> StrategyProvider:
    """Return the active provider based on AI_PROVIDER / OPENAI_API_KEY."""
    mode = settings.AI_PROVIDER.lower()
    if mode == "mock":
        return MockStrategyProvider()
    if mode == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "AI_PROVIDER=openai requires OPENAI_API_KEY to be set"
            )
        return _openai()
    # "auto" (default): OpenAI when a key is present, otherwise mock.
    if settings.OPENAI_API_KEY:
        return _openai()
    return MockStrategyProvider()
