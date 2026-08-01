"""Hook domain entity (pure Python)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.hook_status import HookStatus
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone


@dataclass
class Hook:
    """A generated marketing hook for a competitor."""

    competitor_id: int
    hook_type: HookType
    tone: Tone
    title: str
    hook: str
    reason: str
    confidence_score: float
    recommendation_id: int | None = None
    provider: str = "mock"
    status: HookStatus = HookStatus.NEW
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
