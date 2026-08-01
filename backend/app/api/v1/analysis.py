"""AI content-analysis endpoints (v1).

All endpoints require a valid Bearer access token. Ownership is enforced through
the competitor: you can only analyze/read posts under competitors you own;
everything else is a 404.
"""

import math
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_analysis_service, get_current_user
from app.api.v1.schemas.analysis import (
    AnalysisPage,
    AnalysisResponse,
    BatchRunResponse,
)
from app.api.v1.schemas.error import ErrorResponse
from app.application.services.analysis_service import AnalysisService
from app.domain.entities.user import User

router = APIRouter(prefix="/analysis", tags=["analysis"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Post/analysis not found"}}
_CONFLICT = {
    409: {"model": ErrorResponse, "description": "Analysis already exists"}
}
_AI_FAILED = {502: {"model": ErrorResponse, "description": "AI provider failed"}}


@router.post(
    "/run/{post_id}",
    response_model=AnalysisResponse,
    summary="Run (or refresh with ?force=true) AI analysis for one post",
    responses={**_UNAUTHORIZED, **_NOT_FOUND, **_CONFLICT, **_AI_FAILED},
)
def run_analysis(
    post_id: int,
    force: Annotated[
        bool, Query(description="Re-run and overwrite an existing analysis")
    ] = False,
    service: AnalysisService = Depends(get_analysis_service),
    current_user: User = Depends(get_current_user),
) -> AnalysisResponse:
    return AnalysisResponse.from_context(
        service.run(current_user, post_id, force=force)
    )


@router.post(
    "/run-all/{competitor_id}",
    response_model=BatchRunResponse,
    summary="Analyze all of a competitor's un-analyzed posts",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def run_all_analysis(
    competitor_id: int,
    service: AnalysisService = Depends(get_analysis_service),
    current_user: User = Depends(get_current_user),
) -> BatchRunResponse:
    r = service.run_all(current_user, competitor_id)
    return BatchRunResponse(
        total=r.total, analyzed=r.analyzed, skipped=r.skipped, failed=r.failed
    )


# Declared before "/{post_id}" so the literal path wins over the int param.
@router.get(
    "/history",
    response_model=AnalysisPage,
    summary="List your AI analyses (paginated, newest first)",
    responses={**_UNAUTHORIZED},
)
def analysis_history(
    service: AnalysisService = Depends(get_analysis_service),
    current_user: User = Depends(get_current_user),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AnalysisPage:
    items, total = service.list_history(
        current_user, page=page, page_size=page_size
    )
    pages = math.ceil(total / page_size) if page_size else 0
    return AnalysisPage(
        items=[AnalysisResponse.from_context(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{post_id}",
    response_model=AnalysisResponse,
    summary="Get a post's AI analysis",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def get_analysis(
    post_id: int,
    service: AnalysisService = Depends(get_analysis_service),
    current_user: User = Depends(get_current_user),
) -> AnalysisResponse:
    return AnalysisResponse.from_context(service.get_for(current_user, post_id))
