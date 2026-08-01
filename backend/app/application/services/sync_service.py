"""Data-collection use cases: sync an account and read its posts.

The flow: ask the platform's provider for the current profile + recent posts,
refresh the account snapshot (metrics + last_sync), then store the posts with
DB-level deduplication. Ownership is enforced through the competitor, exactly
like the rest of Module 6.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.application.interfaces.post_repository import PostRepository
from app.application.interfaces.social_account_repository import (
    SocialAccountRepository,
)
from app.application.interfaces.social_provider import SocialProvider
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.platform import Platform
from app.domain.entities.post import Post
from app.domain.entities.social_account import SocialAccount
from app.domain.entities.user import User
from app.domain.exceptions import (
    CompetitorNotFoundError,
    SocialAccountNotFoundError,
)
from app.infrastructure.providers import get_provider

DEFAULT_POST_LIMIT = 12


@dataclass
class SyncResult:
    account: SocialAccount
    fetched: int
    new_posts: int
    duplicates: int


class SyncService:
    def __init__(
        self,
        accounts: SocialAccountRepository,
        posts: PostRepository,
        competitors: CompetitorService,
        provider_factory: Callable[[Platform], SocialProvider] = get_provider,
        post_limit: int = DEFAULT_POST_LIMIT,
    ) -> None:
        self._accounts = accounts
        self._posts = posts
        self._competitors = competitors
        self._provider_factory = provider_factory
        self._post_limit = post_limit

    def _get_owned_account(
        self, requester: User, account_id: int
    ) -> SocialAccount:
        account = self._accounts.get_by_id(account_id)
        if account is None:
            raise SocialAccountNotFoundError()
        try:
            self._competitors.get_for(requester, account.competitor_id)
        except CompetitorNotFoundError:
            raise SocialAccountNotFoundError() from None
        return account

    def sync(self, requester: User, account_id: int) -> SyncResult:
        account = self._get_owned_account(requester, account_id)
        provider = self._provider_factory(account.platform)

        profile = provider.fetch_profile(account.username)
        provider_posts = provider.fetch_posts(
            account.username, limit=self._post_limit
        )
        now = datetime.now(timezone.utc)

        # Refresh the account snapshot and stamp last_sync.
        account.followers_count = profile.followers_count
        account.following_count = profile.following_count
        account.posts_count = profile.posts_count
        account.verified = profile.verified
        account.profile_image = profile.profile_image
        account.last_sync = now
        account = self._accounts.update(account)

        # Store posts; the repository skips any we already have.
        entities = [
            Post(
                social_account_id=account.id,
                platform_post_id=pp.platform_post_id,
                media_type=pp.media_type,
                caption=pp.caption,
                media_url=pp.media_url,
                thumbnail_url=pp.thumbnail_url,
                post_url=pp.post_url,
                likes=pp.likes,
                comments=pp.comments,
                shares=pp.shares,
                views=pp.views,
                published_at=pp.published_at,
                scraped_at=now,
            )
            for pp in provider_posts
        ]
        new_posts = self._posts.add_many(entities)

        return SyncResult(
            account=account,
            fetched=len(provider_posts),
            new_posts=new_posts,
            duplicates=len(provider_posts) - new_posts,
        )

    def list_accounts_needing_sync(
        self, older_than_hours: int = 24, limit: int = 100
    ) -> list[SocialAccount]:
        """Auto-sync seam: accounts a scheduler should refresh next.

        A background job (cron / APScheduler / Celery beat) would call this on
        an interval and run ``sync`` for each result. No scheduler is wired in
        this module — only the query and the entry point exist.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=older_than_hours)
        return self._accounts.list_needing_sync(cutoff, limit=limit)
