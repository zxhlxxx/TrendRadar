"""
Router module for content management.
"""

from .content import router as content_router
from .platforms import router as platforms_router
from .publishing import router as publishing_router
from .stats import router as stats_router
from .health import router as health_router

__all__ = [
    "content_router",
    "platforms_router", 
    "publishing_router",
    "stats_router",
    "health_router",
]