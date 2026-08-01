"""ORM models.

Importing this package registers every table on ``Base.metadata``, which
Alembic's autogenerate relies on (see alembic/env.py).
"""

from app.infrastructure.models.ai_analysis import AIAnalysis
from app.infrastructure.models.competitor import Competitor
from app.infrastructure.models.hook import Hook
from app.infrastructure.models.post import Post
from app.infrastructure.models.recommendation import Recommendation
from app.infrastructure.models.refresh_token import RefreshToken
from app.infrastructure.models.social_account import SocialAccount
from app.infrastructure.models.strategy import Strategy
from app.infrastructure.models.user import User

__all__ = [
    "AIAnalysis",
    "Competitor",
    "Hook",
    "Post",
    "Recommendation",
    "RefreshToken",
    "SocialAccount",
    "Strategy",
    "User",
]
