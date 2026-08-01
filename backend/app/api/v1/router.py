"""Version 1 API router aggregator.

All v1 endpoint routers are included here, then this single router is mounted
under the API_V1_PREFIX in app.main.
"""

from fastapi import APIRouter

from app.api.v1 import (
    analysis,
    auth,
    benchmark,
    competitors,
    dashboard,
    hooks,
    media,
    posts,
    recommendations,
    social_accounts,
    strategies,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(competitors.router)
api_router.include_router(social_accounts.router)
api_router.include_router(posts.router)
api_router.include_router(analysis.router)
api_router.include_router(benchmark.router)
api_router.include_router(recommendations.router)
api_router.include_router(dashboard.router)
api_router.include_router(hooks.router)
api_router.include_router(strategies.router)
api_router.include_router(media.router)
