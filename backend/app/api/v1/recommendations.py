"""AI recommendation endpoints (v1).

All JWT-protected and owner-scoped (through the competitor). Reuses Module 7/8
outputs — no new data collection or AI analysis.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_recommendation_service
from app.api.v1.schemas.error import ErrorResponse
from app.api.v1.schemas.recommendation import (
    BatchRunResponse,
    RecommendationPage,
    RecommendationResponse,
    RecommendationStatsResponse,
    StatusUpdateRequest,
)
from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
)
from app.application.services.recommendation_service import (
    RecommendationService,
)
from app.domain.entities.priority import Priority
from app.domain.entities.recommendation_category import RecommendationCategory
from app.domain.entities.recommendation_status import RecommendationStatus
from app.domain.entities.user import User

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Not found"}}


_SortBy = Literal[
    "priority",
    "confidence_score",
    "created_at",
    "updated_at",
    "category",
    "status",
    "title",
]
_Order = Literal["asc", "desc"]


def recommendation_filters(
    competitor_id: Annotated[int | None, Query(ge=1)] = None,
    category: Annotated[RecommendationCategory | None, Query()] = None,
    priority: Annotated[Priority | None, Query()] = None,
    status: Annotated[RecommendationStatus | None, Query()] = None,
    search: Annotated[
        str | None,
        Query(min_length=1, max_length=100, description="Match title/text"),
    ] = None,
) -> RecommendationFilters:
    return RecommendationFilters(
        competitor_id=competitor_id,
        category=category,
        priority=priority,
        status=status,
        search=search,
    )


@router.post(
    "/run/{competitor_id}",
    response_model=list[RecommendationResponse],
    summary="Generate recommendations for one competitor (upsert per category)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def run_for_competitor(
    competitor_id: int,
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> list[RecommendationResponse]:
    return [
        RecommendationResponse.from_context(c)
        for c in service.run(current_user, competitor_id)
    ]


@router.post(
    "/run-all",
    response_model=BatchRunResponse,
    summary="Generate recommendations for all your competitors",
    responses={**_UNAUTHORIZED},
)
def run_all(
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> BatchRunResponse:
    r = service.run_all(current_user)
    return BatchRunResponse(competitors=r.competitors, generated=r.generated)


@router.get(
    "",
    response_model=RecommendationPage,
    summary="List recommendations (paginated, filterable)",
    responses={**_UNAUTHORIZED},
)
def list_recommendations(
    filters: RecommendationFilters = Depends(recommendation_filters),
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
    sort_by: Annotated[_SortBy | None, Query()] = None,
    order: Annotated[_Order, Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> RecommendationPage:
    items, total = service.list_for(
        current_user,
        filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )
    pages = math.ceil(total / page_size) if page_size else 0
    return RecommendationPage(
        items=[RecommendationResponse.from_context(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/stats",
    response_model=RecommendationStatsResponse,
    summary="Aggregate KPI counts over your recommendations",
    responses={**_UNAUTHORIZED},
)
def recommendation_stats(
    filters: RecommendationFilters = Depends(recommendation_filters),
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> RecommendationStatsResponse:
    # Declared before /{recommendation_id} so the literal path wins the match.
    return RecommendationStatsResponse.model_validate(
        service.stats(current_user, filters)
    )


@router.get(
    "/{recommendation_id}",
    response_model=RecommendationResponse,
    summary="Get a single recommendation",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_recommendation(
    recommendation_id: int,
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> RecommendationResponse:
    return RecommendationResponse.from_context(
        service.get_for(current_user, recommendation_id)
    )


@router.patch(
    "/{recommendation_id}/status",
    response_model=RecommendationResponse,
    summary="Update a recommendation's status",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def update_recommendation_status(
    recommendation_id: int,
    payload: StatusUpdateRequest,
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> RecommendationResponse:
    return RecommendationResponse.from_context(
        service.update_status(current_user, recommendation_id, payload.status)
    )


@router.delete(
    "/{recommendation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a recommendation",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def delete_recommendation(
    recommendation_id: int,
    service: RecommendationService = Depends(get_recommendation_service),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a recommendation the user owns (through its competitor)."""
    service.delete_for(current_user, recommendation_id)
