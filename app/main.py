"""Application entrypoint for FastAPI server."""

from __future__ import annotations

from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import setup_logging
from app.infrastructure.db.base import Base
from app.infrastructure.db.session import engine
from app.interface.api.router import api_router

setup_logging()
app = FastAPI(title=settings.app_name)


@app.on_event("startup")
def on_startup() -> None:
    """Initialize database schema on application startup."""
    Base.metadata.create_all(bind=engine)


app.include_router(api_router)


if __name__ == "__main__":
    print("app_title:", app.title)
    print("route_count:", len(app.routes))
