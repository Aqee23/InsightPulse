"""Executive dashboard endpoint (v1).

Read-only, JWT-protected, owner-scoped. Aggregates existing Module 5-9 data via
DashboardService — no new data collection, AI, or duplicate queries.
"""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_dashboard_service
from app.api.v1.benchmark import benchmark_filters
from app.api.v1.schemas.dashboard import DashboardSummaryResponse
from app.api.v1.schemas.error import ErrorResponse
from app.application.interfaces.benchmark_repository import BenchmarkFilters
from app.application.services.dashboard_service import DashboardService
from app.domain.entities.user import User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Not authenticated"}}


@router.get(
    "",
    response_model=DashboardSummaryResponse,
    summary="Executive summary across all modules",
    responses={**_UNAUTHORIZED},
)
def get_dashboard(
    filters: BenchmarkFilters = Depends(benchmark_filters),
    service: DashboardService = Depends(get_dashboard_service),
    current_user: User = Depends(get_current_user),
) -> DashboardSummaryResponse:
    return DashboardSummaryResponse.model_validate(
        service.summary(current_user, filters)
    )
