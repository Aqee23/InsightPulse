"""Executive dashboard response schema (read model -> API)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DashboardSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_competitors: int
    active_accounts: int
    total_posts: int
    analyzed_posts: int
    recommendations: int
    high_priority_recommendations: int
    hooks_generated: int
    stop_actions: int
    start_actions: int
    continue_actions: int
    average_sentiment: float
    average_engagement: float
    average_ai_confidence: float
    last_sync: datetime | None
    system_health: str
