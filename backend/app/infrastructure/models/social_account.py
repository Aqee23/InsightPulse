"""SQLAlchemy ORM model for the ``social_accounts`` table."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.models.competitor import Competitor
    from app.infrastructure.models.post import Post


class SocialAccount(Base):
    """A competitor's social account. Ownership flows through the competitor."""

    __tablename__ = "social_accounts"
    __table_args__ = (
        # One account per platform per competitor (duplicate-account guard).
        UniqueConstraint(
            "competitor_id", "platform", name="uq_social_account_competitor_platform"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(
        ForeignKey("competitors.id", ondelete="CASCADE"), index=True, nullable=False
    )
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_url: Mapped[str] = mapped_column(String(512), nullable=False)
    profile_image: Mapped[str | None] = mapped_column(String(512), nullable=True)
    followers_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    following_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    posts_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_sync: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Each social account belongs to exactly one competitor.
    competitor: Mapped["Competitor"] = relationship(
        back_populates="social_accounts"
    )

    # One account has many collected posts.
    posts: Mapped[list["Post"]] = relationship(
        back_populates="social_account",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<SocialAccount id={self.id} competitor_id={self.competitor_id} "
            f"platform={self.platform!r} username={self.username!r}>"
        )
