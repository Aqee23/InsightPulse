"""Operational health endpoint.

Unversioned (`/health`) so infrastructure (Docker, load balancers, k8s probes)
can check liveness/readiness. Reports application status and database
connectivity; returns 503 when the database is unreachable.
"""

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.infrastructure.database import check_database_connection


class HealthResponse(BaseModel):
    """Health check response body."""

    status: str
    environment: str
    database: str


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(response: Response) -> HealthResponse:
    """Return app status and database connectivity.

    200 when the database is reachable, 503 (Service Unavailable) otherwise.
    """
    db_ok = check_database_connection()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status="ok" if db_ok else "degraded",
        environment=settings.ENVIRONMENT,
        database="connected" if db_ok else "disconnected",
    )
