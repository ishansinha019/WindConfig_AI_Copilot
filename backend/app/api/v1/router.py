from fastapi import APIRouter

from app.api.v1.ai import router as ai_router
from app.api.v1.auth import router as auth_router
from app.api.v1.availability_configurations import router as availability_configurations_router
from app.api.v1.catalog import router as catalog_router
from app.api.v1.contracts import router as contracts_router
from app.api.v1.health import router as health_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(catalog_router)
api_router.include_router(contracts_router)
api_router.include_router(availability_configurations_router)
api_router.include_router(ai_router)
