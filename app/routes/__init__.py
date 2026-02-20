"""
Routes package – assembles all sub-routers.

Exports a single `router` that main.py includes, keeping
the application entry point unchanged.
"""

from fastapi import APIRouter

from app.routes.health import router as health_router
from app.routes.transactions import router as transactions_router
from app.routes.wallets import router as wallets_router

router = APIRouter()
router.include_router(health_router)

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(transactions_router)
api_v1.include_router(wallets_router)

router.include_router(api_v1)

