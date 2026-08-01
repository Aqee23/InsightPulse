"""Social-account endpoints (v1).

All endpoints require a valid Bearer access token (get_current_user). Ownership
is enforced by the service *through the competitor*: a user can only see or
change accounts under competitors they own; everything else is a 404.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    get_current_user,
    get_post_service,
    get_social_account_service,
    get_sync_service,
)
from app.api.v1.schemas.error import ErrorResponse
from app.api.v1.schemas.post import PostPage, PostResponse
from app.api.v1.schemas.social_account import (
    SocialAccountCreate,
    SocialAccountResponse,
    SocialAccountUpdate,
    SyncResultResponse,
    SyncSummary,
)
from app.application.services.post_service import PostService
from app.application.services.social_account_service import SocialAccountService
from app.application.services.sync_service import SyncService
from app.domain.entities.media_type import MediaType
from app.domain.entities.user import User

router = APIRouter(prefix="/social-accounts", tags=["social-accounts"])

# Reusable documented error responses (shown in Swagger).
_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {
    404: {"model": ErrorResponse, "description": "Social account not found"}
}
_DUPLICATE = {
    409: {
        "model": ErrorResponse,
        "description": "Platform already connected for this competitor",
    }
}
_VALIDATION = {422: {"model": ErrorResponse, "description": "Validation error"}}


@router.post(
    "",
    response_model=SocialAccountResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Connect a social account to a competitor",
    responses={**_UNAUTHORIZED, **_NOT_FOUND, **_DUPLICATE, **_VALIDATION},
)
def create_social_account(
    payload: SocialAccountCreate,
    service: SocialAccountService = Depends(get_social_account_service),
    current_user: User = Depends(get_current_user),
) -> SocialAccountResponse:
    account = service.create(
        current_user,
        competitor_id=payload.competitor_id,
        platform=payload.platform,
        username=payload.username,
        profile_url=payload.profile_url,
        profile_image=payload.profile_image,
    )
    return SocialAccountResponse.model_validate(account)


@router.get(
    "",
    response_model=list[SocialAccountResponse],
    summary="List social accounts (all of yours, or one competitor's)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def list_social_accounts(
    competitor_id: Annotated[
        int | None,
        Query(ge=1, description="Filter to one competitor; omit for all yours"),
    ] = None,
    service: SocialAccountService = Depends(get_social_account_service),
    current_user: User = Depends(get_current_user),
) -> list[SocialAccountResponse]:
    if competitor_id is not None:
        contexts = service.list_for(current_user, competitor_id)
    else:
        contexts = service.list_all_for_owner(current_user)
    return [SocialAccountResponse.from_context(c) for c in contexts]


@router.get(
    "/{account_id}",
    response_model=SocialAccountResponse,
    summary="Get a single social account",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_social_account(
    account_id: int,
    service: SocialAccountService = Depends(get_social_account_service),
    current_user: User = Depends(get_current_user),
) -> SocialAccountResponse:
    account = service.get_for(current_user, account_id)
    return SocialAccountResponse.model_validate(account)


@router.put(
    "/{account_id}",
    response_model=SocialAccountResponse,
    summary="Update a social account",
    responses={**_UNAUTHORIZED, **_NOT_FOUND, **_DUPLICATE, **_VALIDATION},
)
def update_social_account(
    account_id: int,
    payload: SocialAccountUpdate,
    service: SocialAccountService = Depends(get_social_account_service),
    current_user: User = Depends(get_current_user),
) -> SocialAccountResponse:
    account = service.update_for(
        current_user, account_id, payload.model_dump(exclude_unset=True)
    )
    return SocialAccountResponse.model_validate(account)


@router.delete(
    "/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Disconnect (delete) a social account",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def delete_social_account(
    account_id: int,
    service: SocialAccountService = Depends(get_social_account_service),
    current_user: User = Depends(get_current_user),
) -> None:
    service.delete_for(current_user, account_id)


# --------------------------------------------------------------------------- #
# Data collection & retrieval (sub-resources of an account).
# --------------------------------------------------------------------------- #
@router.post(
    "/{account_id}/sync",
    response_model=SyncResultResponse,
    summary="Collect the latest posts for an account (manual sync)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def sync_social_account(
    account_id: int,
    service: SyncService = Depends(get_sync_service),
    current_user: User = Depends(get_current_user),
) -> SyncResultResponse:
    result = service.sync(current_user, account_id)
    return SyncResultResponse(
        account=SocialAccountResponse.model_validate(result.account),
        summary=SyncSummary(
            fetched=result.fetched,
            new_posts=result.new_posts,
            duplicates=result.duplicates,
        ),
    )


@router.get(
    "/{account_id}/posts",
    response_model=PostPage,
    summary="List collected posts for an account (paginated, filterable)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def list_account_posts(
    account_id: int,
    service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_user),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    media_type: Annotated[
        MediaType | None, Query(description="Filter by media type")
    ] = None,
    sort_by: Literal[
        "published_at", "likes", "comments", "shares", "views", "scraped_at"
    ] = "published_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> PostPage:
    items, total = service.list_for_account(
        current_user,
        account_id,
        page=page,
        page_size=page_size,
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
