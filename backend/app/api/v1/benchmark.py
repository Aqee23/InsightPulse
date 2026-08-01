"""Competitor benchmarking endpoints (v1).

All read-only, JWT-protected, owner-scoped. No AI — reuses stored Module 6/7
data. A shared filter dependency backs every endpoint.
"""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_benchmark_service, get_current_user
from app.api.v1.schemas.benchmark import (
    BenchmarkOverviewResponse,
    CompetitorBenchmarkResponse,
    TrendPointResponse,
)
from app.api.v1.schemas.error import ErrorResponse
from app.application.interfaces.benchmark_repository import BenchmarkFilters
from app.application.services.benchmark_service import BenchmarkService
from app.domain.entities.platform import Platform
from app.domain.entities.sentiment import Sentiment
from app.domain.entities.user import User

router = APIRouter(prefix="/benchmark", tags=["benchmark"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}
_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Competitor not found"}}

_RankBy = Literal[
    "avg_engagement",
    "avg_likes",
    "avg_comments",
    "avg_views",
    "total_posts",
    "positive_pct",
    "posting_frequency_per_week",
]


def benchmark_filters(
    competitor_ids: Annotated[
        list[int] | None, Query(description="Restrict to these competitor ids")
    ] = None,
    platform: Annotated[Platform | None, Query()] = None,
    date_from: Annotated[datetime | None, Query()] = None,
    date_to: Annotated[datetime | None, Query()] = None,
    content_type: Annotated[str | None, Query()] = None,
    sentiment: Annotated[Sentiment | None, Query()] = None,
) -> BenchmarkFilters:
    return BenchmarkFilters(
        competitor_ids=competitor_ids,
        platform=platform,
        date_from=date_from,
        date_to=date_to,
        content_type=content_type,
        sentiment=sentiment,
    )


@router.get(
    "/overview",
    response_model=BenchmarkOverviewResponse,
    summary="Headline benchmark numbers across your competitors",
    responses={**_UNAUTHORIZED},
)
def benchmark_overview(
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: BenchmarkService = Depends(get_benchmark_service),
    current_user: User = Depends(get_current_user),
) -> BenchmarkOverviewResponse:
    return BenchmarkOverviewResponse.model_validate(
        service.overview(current_user, filters)
    )


@router.get(
    "/competitors",
    response_model=list[CompetitorBenchmarkResponse],
    summary="Compare all competitors (ranked by engagement)",
    responses={**_UNAUTHORIZED},
)
def benchmark_competitors(
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: BenchmarkService = Depends(get_benchmark_service),
    current_user: User = Depends(get_current_user),
) -> list[CompetitorBenchmarkResponse]:
    return [
        CompetitorBenchmarkResponse.model_validate(b)
        for b in service.compare(current_user, filters)
    ]


@router.get(
    "/rankings",
    response_model=list[CompetitorBenchmarkResponse],
    summary="Competitors ranked by a chosen metric",
    responses={**_UNAUTHORIZED},
)
def benchmark_rankings(
    by: _RankBy = "avg_engagement",
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: BenchmarkService = Depends(get_benchmark_service),
    current_user: User = Depends(get_current_user),
) -> list[CompetitorBenchmarkResponse]:
    return [
        CompetitorBenchmarkResponse.model_validate(b)
        for b in service.rankings(current_user, filters, by=by)
    ]


@router.get(
    "/trends",
    response_model=list[TrendPointResponse],
    summary="Weekly posting/engagement/sentiment trends",
    responses={**_UNAUTHORIZED},
)
def benchmark_trends(
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: BenchmarkService = Depends(get_benchmark_service),
    current_user: User = Depends(get_current_user),
) -> list[TrendPointResponse]:
    return [
        TrendPointResponse.model_validate(t)
        for t in service.trends(current_user, filters)
    ]


@router.get(
    "/competitor/{competitor_id}",
    response_model=CompetitorBenchmarkResponse,
    summary="Benchmark for a single competitor",
    responses={**_UNAUTHORIZED, **_NOT_FOUND},
)
def benchmark_competitor(
    competitor_id: int,
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: BenchmarkService = Depends(get_benchmark_service),
    current_user: User = Depends(get_current_user),
) -> CompetitorBenchmarkResponse:
    return CompetitorBenchmarkResponse.model_validate(
        service.competitor(current_user, competitor_id, filters)
    )
