"""External providers (social data + AI analysis + recommendations).

Mock implementations today; real API-backed providers activate via settings.
"""

from app.infrastructure.providers.ai_registry import get_ai_provider
from app.infrastructure.providers.hook_registry import get_hook_provider
from app.infrastructure.providers.mock_ai_provider import MockAIProvider
from app.infrastructure.providers.mock_hook_provider import MockHookProvider
from app.infrastructure.providers.mock_provider import MockSocialProvider
from app.infrastructure.providers.mock_recommendation_provider import (
    MockRecommendationProvider,
)
from app.infrastructure.providers.openai_ai_provider import OpenAIProvider
from app.infrastructure.providers.openai_hook_provider import (
    OpenAIHookProvider,
)
from app.infrastructure.providers.openai_recommendation_provider import (
    OpenAIRecommendationProvider,
)
from app.infrastructure.providers.recommendation_registry import (
    get_recommendation_provider,
)
from app.infrastructure.providers.registry import get_provider
from app.infrastructure.providers.strategy_registry import (
    get_strategy_provider,
)

__all__ = [
    "MockAIProvider",
    "MockHookProvider",
    "MockRecommendationProvider",
    "MockSocialProvider",
    "OpenAIHookProvider",
    "OpenAIProvider",
    "OpenAIRecommendationProvider",
    "get_ai_provider",
    "get_hook_provider",
    "get_provider",
    "get_recommendation_provider",
    "get_strategy_provider",
]
