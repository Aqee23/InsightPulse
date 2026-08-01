"""SQLAlchemy ORM model for the ``hooks`` table."""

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


class Hook(Base):
    """A generated marketing hook.

    Ownership flows through the competitor. A FK ``ON DELETE CASCADE`` removes
    hooks when the competitor is deleted; the recommendation link is
    ``ON DELETE SET NULL`` so deleting a recommendation keeps the hook (it just
    loses the back-reference).
    """

    __tablename__ = "hooks"
    __table_args__ = (
        # One hook per type per competitor (re-generation upserts).
        UniqueConstraint(
            "competitor_id", "hook_type", name="uq_hook_competitor_type"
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
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    hook: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    hook_type: Mapped[str] = mapped_column(String(30), nullable=False)
    tone: Mapped[str] = mapped_column(String(20), nullable=False)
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
            f"<Hook id={self.id} competitor_id={self.competitor_id} "
            f"hook_type={self.hook_type!r} status={self.status!r}>"
        )
