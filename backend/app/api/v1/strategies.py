"""Stop / Start / Continue strategy endpoints (v1).

All JWT-protected and owner-scoped (through the competitor). Reuses Module
8/9/10 outputs — no new data collection or AI analysis.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_strategy_service
from app.api.v1.schemas.error import ErrorResponse
from app.api.v1.schemas.strategy import (
    BatchRunResponse,
    StatusUpdateRequest,
    StrategyPage,
    StrategyResponse,
    StrategyStatsResponse,
)
from app.application.interfaces.strategy_repository import StrategyFilters
from app.application.services.strategy_service import StrategyService
from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.strategy_type import StrategyType
from app.domain.entities.user import User

router = APIRouter(prefix="/strategies", tags=["strategies"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Not found"}}

_SortBy = Literal[
    "confidence_score",
    "created_at",
    "updated_at",
    "strategy_type",
    "category",
    "status",
    "title",
]
_Order = Literal["asc", "desc"]


def strategy_filters(
    competitor_id: Annotated[int | None, Query(ge=1)] = None,
    strategy_type: Annotated[StrategyType | None, Query()] = None,
    category: Annotated[StrategyCategory | None, Query()] = None,
    status: Annotated[StrategyStatus | None, Query()] = None,
    search: Annotated[
        str | None,
        Query(min_length=1, max_length=100, description="Match title/text"),
    ] = None,
) -> StrategyFilters:
    return StrategyFilters(
        competitor_id=competitor_id,
        strategy_type=strategy_type,
        category=category,
        status=status,
        search=search,
    )


@router.post(
    "/generate/{competitor_id}",
    response_model=list[StrategyResponse],
    summary="Generate strategies for one competitor (upsert per category)",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def generate_for_competitor(
    competitor_id: int,
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> list[StrategyResponse]:
    return [
        StrategyResponse.from_context(c)
        for c in service.run(current_user, competitor_id)
    ]


@router.post(
    "/generate-all",
    response_model=BatchRunResponse,
    summary="Generate strategies for all your competitors",
    responses={**_UNAUTHORIZED},
)
def generate_all(
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> BatchRunResponse:
    r = service.run_all(current_user)
    return BatchRunResponse(competitors=r.competitors, generated=r.generated)


@router.get(
    "/stats",
    response_model=StrategyStatsResponse,
    summary="Aggregate KPI counts over your strategies",
    responses={**_UNAUTHORIZED},
)
def strategy_stats(
    filters: StrategyFilters = Depends(strategy_filters),
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> StrategyStatsResponse:
    # Declared before /{strategy_id} so the literal path wins the match.
    return StrategyStatsResponse.model_validate(
        service.stats(current_user, filters)
    )


@router.get(
    "",
    response_model=StrategyPage,
    summary="List strategies (paginated, filterable, searchable)",
    responses={**_UNAUTHORIZED},
)
def list_strategies(
    filters: StrategyFilters = Depends(strategy_filters),
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
    sort_by: Annotated[_SortBy | None, Query()] = None,
    order: Annotated[_Order, Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> StrategyPage:
    items, total = service.list_for(
        current_user,
        filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )
    pages = math.ceil(total / page_size) if page_size else 0
    return StrategyPage(
        items=[StrategyResponse.from_context(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{strategy_id}",
    response_model=StrategyResponse,
    summary="Get a single strategy",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_strategy(
    strategy_id: int,
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> StrategyResponse:
    return StrategyResponse.from_context(
        service.get_for(current_user, strategy_id)
    )


@router.patch(
    "/{strategy_id}/status",
    response_model=StrategyResponse,
    summary="Update a strategy's status",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def update_strategy_status(
    strategy_id: int,
    payload: StatusUpdateRequest,
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> StrategyResponse:
    return StrategyResponse.from_context(
        service.update_status(current_user, strategy_id, payload.status)
    )


@router.delete(
    "/{strategy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a strategy",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def delete_strategy(
    strategy_id: int,
    service: StrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user),
) -> None:
    service.delete_for(current_user, strategy_id)
