"""SQLAlchemy ORM model for the ``strategies`` table."""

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


class Strategy(Base):
    """A generated Stop/Start/Continue strategy.

    Ownership flows through the competitor (``ON DELETE CASCADE``). The
    recommendation/hook links are ``ON DELETE SET NULL`` so deleting a source
    keeps the strategy, just dropping the back-reference.
    """

    __tablename__ = "strategies"
    __table_args__ = (
        # One strategy per category per competitor (re-generation upserts).
        UniqueConstraint(
            "competitor_id", "category", name="uq_strategy_competitor_category"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(
        ForeignKey("competitors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    hook_id: Mapped[int | None] = mapped_column(
        ForeignKey("hooks.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    strategy_type: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    provider: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="mock"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="new"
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
            f"<Strategy id={self.id} competitor_id={self.competitor_id} "
            f"category={self.category!r} type={self.strategy_type!r} "
            f"status={self.status!r}>"
        )
