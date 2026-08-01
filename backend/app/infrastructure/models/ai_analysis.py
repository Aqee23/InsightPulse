"""SQLAlchemy ORM model for the ``ai_analyses`` table."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.models.post import Post


class AIAnalysis(Base):
    """AI-generated insights for a post. One analysis per post (unique post_id)."""

    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True enforces one analysis per post (one-to-one) and indexes it.
    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    sentiment: Mapped[str] = mapped_column(String(20), nullable=False)
    tone: Mapped[str] = mapped_column(String(50), nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(50), nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    keywords: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    cta: Mapped[str | None] = mapped_column(Text, nullable=True)
    engagement_prediction: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # One-to-one back to the analyzed post.
    post: Mapped["Post"] = relationship(back_populates="analysis")

    def __repr__(self) -> str:
        return (
            f"<AIAnalysis id={self.id} post_id={self.post_id} "
            f"sentiment={self.sentiment!r}>"
        )
