"""Repository port for AI-analysis persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities.ai_analysis import AIAnalysis
from app.domain.entities.platform import Platform


@dataclass
class AIAnalysisWithContext:
    """An analysis plus the post/account/competitor context for display."""

    analysis: AIAnalysis
    post_caption: str | None
    platform: Platform
    username: str
    competitor_id: int
    competitor_name: str
    social_account_id: int


class AIAnalysisRepository(ABC):
    @abstractmethod
    def get_by_post_id(self, post_id: int) -> AIAnalysis | None:
        """Return the analysis for a post, or None."""
        raise NotImplementedError

    @abstractmethod
    def upsert(self, analysis: AIAnalysis) -> AIAnalysis:
        """Insert a new analysis, or overwrite the existing one for the post."""
        raise NotImplementedError

    @abstractmethod
    def list_for_owner(
        self, owner_id: int, *, page: int, page_size: int
    ) -> tuple[list[AIAnalysisWithContext], int]:
        """Return a page of the owner's analyses (newest first) + total."""
        raise NotImplementedError

    @abstractmethod
    def average_confidence_for_owner(self, owner_id: int) -> float:
        """Average AI confidence across the owner's analyses (0.0 if none)."""
        raise NotImplementedError
