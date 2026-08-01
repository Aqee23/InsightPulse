"""SQLAlchemy implementation of the PostRepository port."""

from sqlalchemy import Select, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.application.interfaces.post_repository import (
    PostRepository,
    PostWithContext,
)
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.entities.post import Post as PostEntity
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.post import Post as PostModel
from app.infrastructure.models.social_account import (
    SocialAccount as SocialAccountModel,
)

# Columns a client may sort posts by (whitelist -> no SQL injection via sort_by).
_SORTABLE = {
    "published_at": PostModel.published_at,
    "likes": PostModel.likes,
    "comments": PostModel.comments,
    "shares": PostModel.shares,
    "views": PostModel.views,
    "scraped_at": PostModel.scraped_at,
}


class SqlAlchemyPostRepository(PostRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def add_many(self, posts: list[PostEntity]) -> int:
        if not posts:
            return 0
        rows = [
            {
                "social_account_id": p.social_account_id,
                "platform_post_id": p.platform_post_id,
                "caption": p.caption,
                "media_type": p.media_type.value,
                "media_url": p.media_url,
                "thumbnail_url": p.thumbnail_url,
                "post_url": p.post_url,
                "likes": p.likes,
                "comments": p.comments,
                "shares": p.shares,
                "views": p.views,
                "published_at": p.published_at,
                "scraped_at": p.scraped_at,
            }
            for p in posts
        ]
        # ON CONFLICT DO NOTHING on (social_account_id, platform_post_id):
        # already-stored posts are skipped; RETURNING counts new inserts.
        stmt = (
            pg_insert(PostModel)
            .values(rows)
            .on_conflict_do_nothing(
                constraint="uq_post_account_platform_post_id"
            )
            .returning(PostModel.id)
        )
        inserted = len(self._db.execute(stmt).fetchall())
        self._db.commit()
        return inserted

    def _filtered(
        self,
        stmt: Select,
        *,
        owner_id: int | None,
        account_id: int | None,
        competitor_id: int | None,
        platform: Platform | None,
        media_type: MediaType | None,
    ) -> Select:
        stmt = stmt.join(
            SocialAccountModel,
            PostModel.social_account_id == SocialAccountModel.id,
        ).join(
            CompetitorModel,
            SocialAccountModel.competitor_id == CompetitorModel.id,
        )
        if owner_id is not None:
            stmt = stmt.where(CompetitorModel.user_id == owner_id)
        if account_id is not None:
            stmt = stmt.where(PostModel.social_account_id == account_id)
        if competitor_id is not None:
            stmt = stmt.where(CompetitorModel.id == competitor_id)
        if platform is not None:
            stmt = stmt.where(SocialAccountModel.platform == platform.value)
        if media_type is not None:
            stmt = stmt.where(PostModel.media_type == media_type.value)
        return stmt

    def list_posts(
        self,
        *,
        owner_id: int | None = None,
        account_id: int | None = None,
        competitor_id: int | None = None,
        platform: Platform | None = None,
        media_type: MediaType | None = None,
        page: int,
        page_size: int,
        sort_by: str = "published_at",
        sort_order: str = "desc",
    ) -> tuple[list[PostWithContext], int]:
        filters = dict(
            owner_id=owner_id,
            account_id=account_id,
            competitor_id=competitor_id,
            platform=platform,
            media_type=media_type,
        )
        total = self._db.execute(
            self._filtered(select(func.count()).select_from(PostModel), **filters)
        ).scalar_one()

        column = _SORTABLE.get(sort_by, PostModel.published_at)
        primary = column.asc() if sort_order == "asc" else column.desc()
        stmt = self._filtered(
            select(
                PostModel,
                SocialAccountModel.platform,
                SocialAccountModel.username,
                CompetitorModel.id,
                CompetitorModel.company_name,
            ),
            **filters,
        )
        # id as a stable tie-breaker so pagination is deterministic.
        stmt = (
            stmt.order_by(primary, PostModel.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [self._row_to_context(row) for row in self._db.execute(stmt).all()]
        return items, total

    def get_with_context(self, post_id: int) -> PostWithContext | None:
        stmt = self._filtered(
            select(
                PostModel,
                SocialAccountModel.platform,
                SocialAccountModel.username,
                CompetitorModel.id,
                CompetitorModel.company_name,
            ),
            owner_id=None,
            account_id=None,
            competitor_id=None,
            platform=None,
            media_type=None,
        ).where(PostModel.id == post_id)
        row = self._db.execute(stmt).first()
        return self._row_to_context(row) if row is not None else None

    def _row_to_context(self, row) -> PostWithContext:
        model, platform, username, competitor_id, competitor_name = row
        return PostWithContext(
            post=self._to_entity(model),
            platform=Platform(platform),
            username=username,
            competitor_id=competitor_id,
            competitor_name=competitor_name,
        )

    @staticmethod
    def _to_entity(model: PostModel) -> PostEntity:
        return PostEntity(
            id=model.id,
            social_account_id=model.social_account_id,
            platform_post_id=model.platform_post_id,
            media_type=MediaType(model.media_type),
            caption=model.caption,
            media_url=model.media_url,
            thumbnail_url=model.thumbnail_url,
            post_url=model.post_url,
            likes=model.likes,
            comments=model.comments,
            shares=model.shares,
            views=model.views,
            published_at=model.published_at,
            scraped_at=model.scraped_at,
            created_at=model.created_at,
        )
