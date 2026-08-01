"""Hook request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.application.interfaces.hook_repository import HookWithCompetitor
from app.domain.entities.hook_status import HookStatus
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone


class HookResponse(BaseModel):
    """A stored hook enriched with its competitor name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    competitor_id: int
    competitor_name: str
    recommendation_id: int | None
    hook_type: HookType
    tone: Tone
    title: str
    hook: str
    reason: str
    confidence_score: float
    provider: str
    status: HookStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_context(cls, ctx: HookWithCompetitor) -> "HookResponse":
        h = ctx.hook
        return cls(
            id=h.id,
            competitor_id=h.competitor_id,
            competitor_name=ctx.competitor_name,
            recommendation_id=h.recommendation_id,
            hook_type=h.hook_type,
            tone=h.tone,
            title=h.title,
            hook=h.hook,
            reason=h.reason,
            confidence_score=h.confidence_score,
            provider=h.provider,
            status=h.status,
            created_at=h.created_at,
            updated_at=h.updated_at,
        )


class HookPage(BaseModel):
    items: list[HookResponse]
    total: int
    page: int
    page_size: int
    pages: int


class BatchRunResponse(BaseModel):
    competitors: int
    generated: int


class HookStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total: int
    high_confidence: int
    copied: int
    approved: int
    rejected: int
    new: int
    avg_confidence: float
    generated_today: int


class StatusUpdateRequest(BaseModel):
    status: HookStatus
