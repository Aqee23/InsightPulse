"""SQLAlchemy ORM model for the ``recommendations`` table."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class Recommendation(Base):
    """A strategic recommendation. Ownership flows through the competitor.

    A FK ``ON DELETE CASCADE`` removes recommendations when the competitor is
    deleted; no ORM relationship is added to the Competitor model.
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        # One recommendation per category per competitor (re-run upserts).
        UniqueConstraint(
            "competitor_id",
            "category",
            name="uq_recommendation_competitor_category",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(
        ForeignKey("competitors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="new"
    )
    # Which engine produced this row (mock rule-engine or an LLM provider).
    provider: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="mock", default="mock"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Recommendation id={self.id} competitor_id={self.competitor_id} "
            f"category={self.category!r} status={self.status!r}>"
        )
