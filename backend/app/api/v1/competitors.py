"""Competitor management endpoints (v1).

All endpoints require a valid Bearer access token (get_current_user). The
service enforces ownership; domain errors are mapped to HTTP by the global
exception handlers. The API exposes ``status`` ("active"/"inactive"), which maps
to the ``is_active`` boolean at this boundary.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_competitor_service, get_current_user
from app.api.v1.schemas.competitor import (
    CompetitorCreate,
    CompetitorPage,
    CompetitorResponse,
    CompetitorStatusUpdate,
    CompetitorUpdate,
)
from app.api.v1.schemas.error import ErrorResponse
from app.application.services.competitor_service import CompetitorService
from app.domain.entities.competitor import Competitor
from app.domain.entities.user import User

router = APIRouter(prefix="/competitors", tags=["competitors"])

# Reusable documented error responses (shown in Swagger).
_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Competitor not found"}}
_DUPLICATE = {
    409: {"model": ErrorResponse, "description": "Website already tracked"}
}
_VALIDATION = {422: {"model": ErrorResponse, "description": "Validation error"}}


def _to_page(
    items: list[Competitor], total: int, page: int, page_size: int
) -> CompetitorPage:
    pages = math.ceil(total / page_size) if page_size else 0
    return CompetitorPage(
        items=[CompetitorResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


# --------------------------------------------------------------------------- #
# Collection routes — declared BEFORE "/{competitor_id}" so literal paths like
# "/search" and "/industries" are matched before the int id route.
# --------------------------------------------------------------------------- #
@router.get(
    "",
    response_model=CompetitorPage,
    summary="List competitors (paginated, searchable, filterable)",
    responses={**_UNAUTHORIZED},
)
def list_competitors(
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[
        str | None, Query(max_length=255, description="Match company name / industry")
    ] = None,
    industry: Annotated[
        str | None, Query(max_length=120, description="Filter by industry")
    ] = None,
    status: Annotated[
        Literal["active", "inactive"] | None,
        Query(description="Filter by status"),
    ] = None,
    sort_by: Annotated[Literal["company_name", "created_at"], Query()] = "created_at",
    sort_order: Annotated[Literal["asc", "desc"], Query()] = "desc",
) -> CompetitorPage:
    """List the user's competitors (admins see all) with pagination, search,
    industry/status filters, and sorting."""
    is_active = None if status is None else status == "active"
    items, total = service.list_competitors(
        current_user,
        page=page,
        page_size=page_size,
        search=search,
        industry=industry,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return _to_page(items, total, page, page_size)


@router.get(
    "/search",
    response_model=CompetitorPage,
    summary="Search competitors by company name / industry",
    responses={**_UNAUTHORIZED},
)
def search_competitors(
    q: Annotated[
        str, Query(min_length=1, max_length=255, description="Search query")
    ],
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CompetitorPage:
    """Search the user's competitors by company name or industry."""
    items, total = service.search_competitors(
        current_user, query=q, page=page, page_size=page_size
    )
    return _to_page(items, total, page, page_size)


@router.get(
    "/industries",
    response_model=list[str],
    summary="List the distinct industries (for the filter dropdown)",
    responses={**_UNAUTHORIZED},
)
def list_industries(
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> list[str]:
    """Return the distinct industries across the user's competitors."""
    return service.industries(current_user)


@router.post(
    "",
    response_model=CompetitorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a competitor",
    responses={**_UNAUTHORIZED, **_DUPLICATE, **_VALIDATION},
)
def create_competitor(
    payload: CompetitorCreate,
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> CompetitorResponse:
    """Create a competitor owned by the authenticated user."""
    competitor = service.create(
        owner=current_user,
        company_name=payload.company_name,
        website=payload.website,
        industry=payload.industry,
        description=payload.description,
        logo_url=payload.logo_url,
        country=payload.country,
        notes=payload.notes,
    )
    return CompetitorResponse.model_validate(competitor)


# --------------------------------------------------------------------------- #
# Item routes
# --------------------------------------------------------------------------- #
@router.get(
    "/{competitor_id}",
    response_model=CompetitorResponse,
    summary="Get a competitor by id",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_competitor(
    competitor_id: int,
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> CompetitorResponse:
    """Get one competitor the user owns (404 if not found or not theirs)."""
    competitor = service.get_for(current_user, competitor_id)
    return CompetitorResponse.model_validate(competitor)


@router.put(
    "/{competitor_id}",
    response_model=CompetitorResponse,
    summary="Update a competitor",
    responses={**_UNAUTHORIZED, **_NOT_FOUND, **_DUPLICATE, **_VALIDATION},
)
def update_competitor(
    competitor_id: int,
    payload: CompetitorUpdate,
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> CompetitorResponse:
    """Partially update a competitor the user owns (only sent fields change)."""
    competitor = service.update_for(
        current_user, competitor_id, payload.model_dump(exclude_unset=True)
    )
    return CompetitorResponse.model_validate(competitor)


@router.patch(
    "/{competitor_id}/status",
    response_model=CompetitorResponse,
    summary="Activate / deactivate a competitor",
    responses={**_UNAUTHORIZED, **_NOT_FOUND, **_VALIDATION},
)
def update_competitor_status(
    competitor_id: int,
    payload: CompetitorStatusUpdate,
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> CompetitorResponse:
    """Set a competitor's status to active or inactive (owner only)."""
    competitor = service.set_status(
        current_user, competitor_id, is_active=payload.status == "active"
    )
    return CompetitorResponse.model_validate(competitor)


@router.delete(
    "/{competitor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a competitor",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def delete_competitor(
    competitor_id: int,
    service: CompetitorService = Depends(get_competitor_service),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a competitor the user owns."""
    service.delete_for(current_user, competitor_id)
