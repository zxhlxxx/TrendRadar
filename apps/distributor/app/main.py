"""
Main FastAPI application for the distributor backend service.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .config import settings
from .routers import (
    content_router,
    platforms_router,
    publishing_router,
    stats_router,
    health_router,
)
from .db import init_db
from .dependencies import get_db, get_background_tasks


# Create FastAPI app
app = FastAPI(
    title="TrendRadar Distributor API",
    description="Backend service for multi-platform content distribution",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT == "development" else None,
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


# Include routers
app.include_router(health_router, prefix="/health", tags=["health"])
app.include_router(content_router, prefix="/api/v1/content", tags=["content"])
app.include_router(platforms_router, prefix="/api/v1/platforms", tags=["platforms"])
app.include_router(publishing_router, prefix="/api/v1/publish", tags=["publishing"])
app.include_router(stats_router, prefix="/api/v1/stats", tags=["stats"])


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    init_db()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    # Add any cleanup logic here
    pass


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if not settings.DEBUG else "debug",
    )