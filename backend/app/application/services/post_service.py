"""Post read use cases (top-level and account-scoped).

Ownership is enforced through the competitor: cross-account listings are scoped
to the requester's own competitors, and single-post / account-scoped reads
verify ownership before returning anything (otherwise a 404 that hides
existence).
"""

from app.application.interfaces.post_repository import (
    PostRepository,
    PostWithContext,
)
from app.application.services.competitor_service import CompetitorService
from app.application.services.social_account_service import SocialAccountService
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.entities.user import User
from app.domain.exceptions import CompetitorNotFoundError, PostNotFoundError


class PostService:
    def __init__(
        self,
        posts: PostRepository,
        competitors: CompetitorService,
        accounts: SocialAccountService,
    ) -> None:
        self._posts = posts
        self._competitors = competitors
        self._accounts = accounts

    def list_for_owner(
        self,
        requester: User,
        *,
        page: int,
        page_size: int,
        platform: Platform | None = None,
        competitor_id: int | None = None,
        social_account_id: int | None = None,
        media_type: MediaType | None = None,
        sort_by: str = "published_at",
        sort_order: str = "desc",
    ) -> tuple[list[PostWithContext], int]:
        # Validate ownership of any narrowing filters (raises 404 if not owned).
        if competitor_id is not None:
            self._competitors.get_for(requester, competitor_id)
        if social_account_id is not None:
            self._accounts.get_for(requester, social_account_id)
        return self._posts.list_posts(
            owner_id=requester.id,
            competitor_id=competitor_id,
            account_id=social_account_id,
            platform=platform,
            media_type=media_type,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def list_for_account(
        self,
        requester: User,
        account_id: int,
        *,
        page: int,
        page_size: int,
        media_type: MediaType | None = None,
        sort_by: str = "published_at",
        sort_order: str = "desc",
    ) -> tuple[list[PostWithContext], int]:
        self._accounts.get_for(requester, account_id)  # ownership check (404)
        return self._posts.list_posts(
            account_id=account_id,
            media_type=media_type,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def get_for_owner(self, requester: User, post_id: int) -> PostWithContext:
        ctx = self._posts.get_with_context(post_id)
        if ctx is None:
            raise PostNotFoundError()
        try:
            self._competitors.get_for(requester, ctx.competitor_id)
        except CompetitorNotFoundError:
            raise PostNotFoundError() from None
        return ctx
