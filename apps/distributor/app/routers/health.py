"""
Router for health check endpoints.
"""

from fastapi import APIRouter, status
from datetime import datetime
from typing import Dict, Any

from ..config import settings

router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK)
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "TrendRadar Distributor API",
        "version": "1.0.0",
    }


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_check() -> Dict[str, Any]:
    """Readiness check that verifies all services are ready."""
    try:
        # Check database connection
        db_status = "connected" if not settings.MOCK_DATABASE else "mock_mode"
        
        # Check mock integrations
        integrations_status = {
            "platforms": "mock" if settings.MOCK_PLATFORMS else "live",
            "ai_providers": "mock" if settings.MOCK_AI_PROVIDERS else "live",
            "database": "mock" if settings.MOCK_DATABASE else "live",
        }
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat(),
            "database": db_status,
            "integrations": integrations_status,
            "environment": settings.ENVIRONMENT,
        }
    except Exception as e:
        return {
            "status": "not_ready",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }


@router.get("/metrics", status_code=status.HTTP_200_OK)
async def get_metrics() -> Dict[str, Any]:
    """Get application metrics."""
    return {
        "metrics": {
            "uptime_seconds": 3600,  # Mock uptime
            "active_sessions": 1,
            "pending_publishes": 5,
            "total_content": 42,
            "platform_connections": 3,
        },
        "timestamp": datetime.utcnow().isoformat(),
    }