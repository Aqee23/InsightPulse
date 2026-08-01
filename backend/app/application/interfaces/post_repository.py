"""Repository port for post persistence."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.entities.post import Post


@dataclass
class PostWithContext:
    """A post plus the account/competitor context needed for display.

    ``platform`` and ``username`` come from the post's social account;
    ``competitor_id``/``competitor_name`` from that account's competitor.
    """

    post: Post
    platform: Platform
    username: str
    competitor_id: int
    competitor_name: str


class PostRepository(ABC):
    @abstractmethod
    def add_many(self, posts: list[Post]) -> int:
        """Bulk-insert posts, skipping any that already exist (dedup).

        Returns the number of rows actually inserted.
        """
        raise NotImplementedError

    @abstractmethod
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
        """Return a page of posts (with context) matching the given filters,
        plus the total count. All filters are optional and combined with AND."""
        raise NotImplementedError

    @abstractmethod
    def get_with_context(self, post_id: int) -> PostWithContext | None:
        """Return a single post with its account/competitor context, or None."""
        raise NotImplementedError
