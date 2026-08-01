"""Post response + pagination schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.application.interfaces.post_repository import PostWithContext
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform


class PostResponse(BaseModel):
    """A single collected post, enriched with its account/competitor context."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    social_account_id: int
    platform: Platform
    username: str
    competitor_id: int
    competitor_name: str
    platform_post_id: str
    caption: str | None
    media_type: MediaType
    media_url: str | None
    thumbnail_url: str | None
    post_url: str | None
    likes: int
    comments: int
    shares: int
    views: int
    published_at: datetime | None
    scraped_at: datetime
    created_at: datetime

    @classmethod
    def from_context(cls, ctx: PostWithContext) -> "PostResponse":
        p = ctx.post
        return cls(
            id=p.id,
            social_account_id=p.social_account_id,
            platform=ctx.platform,
            username=ctx.username,
            competitor_id=ctx.competitor_id,
            competitor_name=ctx.competitor_name,
            platform_post_id=p.platform_post_id,
            caption=p.caption,
            media_type=p.media_type,
            media_url=p.media_url,
            thumbnail_url=p.thumbnail_url,
            post_url=p.post_url,
            likes=p.likes,
            comments=p.comments,
            shares=p.shares,
            views=p.views,
            published_at=p.published_at,
            scraped_at=p.scraped_at,
            created_at=p.created_at,
        )


class PostPage(BaseModel):
    """One page of posts."""

    items: list[PostResponse]
    total: int
    page: int
    page_size: int
    pages: int
