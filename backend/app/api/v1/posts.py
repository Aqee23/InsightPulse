"""Collected-posts endpoints (v1).

Top-level, cross-account reads of the posts collected for the requester's own
competitors. All endpoints require a valid Bearer access token; ownership is
enforced through the competitor (a post under a competitor you don't own is a
404).
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_post_service
from app.api.v1.schemas.error import ErrorResponse
from app.api.v1.schemas.post import PostPage, PostResponse
from app.application.services.post_service import PostService
from app.domain.entities.media_type import MediaType
from app.domain.entities.platform import Platform
from app.domain.entities.user import User

router = APIRouter(prefix="/posts", tags=["posts"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Post not found"}}

_SortBy = Literal[
    "published_at", "likes", "comments", "shares", "views", "scraped_at"
]


@router.get(
    "",
    response_model=PostPage,
    summary="List collected posts across your accounts (paginated, filterable)",
    responses={**_UNAUTHORIZED, 404: {"model": ErrorResponse}},
)
def list_posts(
    service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_user),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    platform: Annotated[
        Platform | None, Query(description="Filter by platform")
    ] = None,
    competitor_id: Annotated[
        int | None, Query(ge=1, description="Filter by competitor")
    ] = None,
    social_account_id: Annotated[
        int | None, Query(ge=1, description="Filter by social account")
    ] = None,
    media_type: Annotated[
        MediaType | None, Query(description="Filter by media type")
    ] = None,
    sort_by: _SortBy = "published_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> PostPage:
    items, total = service.list_for_owner(
        current_user,
        page=page,
        page_size=page_size,
        platform=platform,
        competitor_id=competitor_id,
        social_account_id=social_account_id,
        media_type=media_type,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    pages = math.ceil(total / page_size) if page_size else 0
    return PostPage(
        items=[PostResponse.from_context(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{post_id}",
    response_model=PostResponse,
    summary="Get a single collected post (includes raw fields for detail view)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_post(
    post_id: int,
    service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_user),
) -> PostResponse:
    return PostResponse.from_context(service.get_for_owner(current_user, post_id))
