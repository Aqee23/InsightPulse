"""AI hook generator endpoints (v1).

All JWT-protected and owner-scoped (through the competitor). Reuses Module 8/9
outputs — no new data collection or AI analysis.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_hook_service
from app.api.v1.schemas.error import ErrorResponse
from app.api.v1.schemas.hook import (
    BatchRunResponse,
    HookPage,
    HookResponse,
    HookStatsResponse,
    StatusUpdateRequest,
)
from app.application.interfaces.hook_repository import HookFilters
from app.application.services.hook_service import HookService
from app.domain.entities.hook_status import HookStatus
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone
from app.domain.entities.user import User

router = APIRouter(prefix="/hooks", tags=["hooks"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Not found"}}

_SortBy = Literal[
    "confidence_score",
    "created_at",
    "updated_at",
    "hook_type",
    "tone",
    "status",
    "title",
]
_Order = Literal["asc", "desc"]


def hook_filters(
    competitor_id: Annotated[int | None, Query(ge=1)] = None,
    hook_type: Annotated[HookType | None, Query()] = None,
    tone: Annotated[Tone | None, Query()] = None,
    status: Annotated[HookStatus | None, Query()] = None,
    search: Annotated[
        str | None,
        Query(min_length=1, max_length=100, description="Match title/text"),
    ] = None,
) -> HookFilters:
    return HookFilters(
        competitor_id=competitor_id,
        hook_type=hook_type,
        tone=tone,
        status=status,
        search=search,
    )


@router.post(
    "/generate/{competitor_id}",
    response_model=list[HookResponse],
    summary="Generate hooks for one competitor (upsert per type)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def generate_for_competitor(
    competitor_id: int,
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> list[HookResponse]:
    return [
        HookResponse.from_context(c)
        for c in service.run(current_user, competitor_id)
    ]


@router.post(
    "/generate-all",
    response_model=BatchRunResponse,
    summary="Generate hooks for all your competitors",
    responses={**_UNAUTHORIZED},
)
def generate_all(
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> BatchRunResponse:
    r = service.run_all(current_user)
    return BatchRunResponse(competitors=r.competitors, generated=r.generated)


@router.get(
    "/stats",
    response_model=HookStatsResponse,
    summary="Aggregate KPI counts over your hooks",
    responses={**_UNAUTHORIZED},
)
def hook_stats(
    filters: HookFilters = Depends(hook_filters),
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> HookStatsResponse:
    # Declared before /{hook_id} so the literal path wins the match.
    return HookStatsResponse.model_validate(
        service.stats(current_user, filters)
    )


@router.get(
    "",
    response_model=HookPage,
    summary="List hooks (paginated, filterable, searchable)",
    responses={**_UNAUTHORIZED},
)
def list_hooks(
    filters: HookFilters = Depends(hook_filters),
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
    sort_by: Annotated[_SortBy | None, Query()] = None,
    order: Annotated[_Order, Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> HookPage:
    items, total = service.list_for(
        current_user,
        filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )
    pages = math.ceil(total / page_size) if page_size else 0
    return HookPage(
        items=[HookResponse.from_context(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{hook_id}",
    response_model=HookResponse,
    summary="Get a single hook",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_hook(
    hook_id: int,
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> HookResponse:
    return HookResponse.from_context(service.get_for(current_user, hook_id))


@router.patch(
    "/{hook_id}/status",
    response_model=HookResponse,
    summary="Update a hook's status",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def update_hook_status(
    hook_id: int,
    payload: StatusUpdateRequest,
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> HookResponse:
    return HookResponse.from_context(
        service.update_status(current_user, hook_id, payload.status)
    )


@router.delete(
    "/{hook_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a hook",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def delete_hook(
    hook_id: int,
    service: HookService = Depends(get_hook_service),
    current_user: User = Depends(get_current_user),
) -> None:
    service.delete_for(current_user, hook_id)
