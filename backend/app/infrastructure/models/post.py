"""SQLAlchemy ORM model for the ``posts`` table."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.models.ai_analysis import AIAnalysis
    from app.infrastructure.models.social_account import SocialAccount


class Post(Base):
    """A collected public post. Ownership flows through the social account."""

    __tablename__ = "posts"
    __table_args__ = (
        # A post from a platform can be stored once per account (dedup guard).
        UniqueConstraint(
            "social_account_id",
            "platform_post_id",
            name="uq_post_account_platform_post_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    social_account_id: Mapped[int] = mapped_column(
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    platform_post_id: Mapped[str] = mapped_column(String(255), nullable=False)
    caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    media_type: Mapped[str] = mapped_column(String(20), nullable=False)
    media_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    post_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    shares: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scraped_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Each post belongs to exactly one social account.
    social_account: Mapped["SocialAccount"] = relationship(back_populates="posts")

    # At most one AI analysis per post (one-to-one).
    analysis: Mapped["AIAnalysis | None"] = relationship(
        back_populates="post",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Post id={self.id} social_account_id={self.social_account_id} "
            f"platform_post_id={self.platform_post_id!r}>"
        )
