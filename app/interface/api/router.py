from fastapi import APIRouter

from app.interface.api.routes.health import router as health_router
from app.interface.api.routes.kline import router as kline_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(kline_router)


if __name__ == "__main__":
    print("api_prefix:", api_router.prefix)
    print("route_count:", len(api_router.routes))
