"""
Router for platform management endpoints.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status

from ..dependencies import (
    get_platform_service,
    get_current_active_user,
    MockUser
)

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic models
from pydantic import BaseModel, Field


class PlatformCredentials(BaseModel):
    """Model for platform credentials."""
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    additional_config: Dict[str, Any] = Field(default_factory=dict)


class PlatformCreate(BaseModel):
    """Model for creating a platform configuration."""
    name: str = Field(..., min_length=1, max_length=100)
    platform_type: str = Field(..., regex="^(social_media|forum|video|blog|news|email)$")
    api_endpoint: Optional[str] = None
    credentials: Optional[PlatformCredentials] = None
    settings: Optional[Dict[str, Any]] = Field(default_factory=dict)
    is_active: bool = True
    description: Optional[str] = Field(None, max_length=500)


class PlatformUpdate(BaseModel):
    """Model for updating a platform configuration."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    api_endpoint: Optional[str] = None
    credentials: Optional[PlatformCredentials] = None
    settings: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    description: Optional[str] = Field(None, max_length=500)


class PlatformResponse(BaseModel):
    """Model for platform response."""
    id: str
    name: str
    platform_type: str
    api_endpoint: Optional[str]
    settings: Dict[str, Any]
    is_active: bool
    description: Optional[str]
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime]
    last_tested: Optional[datetime]
    connection_status: str


class PlatformConnectionTest(BaseModel):
    """Model for connection test response."""
    platform_id: str
    status: str
    message: str
    response_time_ms: Optional[int]
    tested_at: datetime


@router.get("/", response_model=List[PlatformResponse])
async def list_platforms(
    platform_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user: MockUser = Depends(get_current_active_user),
    platform_service=Depends(get_platform_service),
):
    """List user's platform configurations."""
    try:
        # Get mock platforms
        platforms = platform_service.get_platforms()
        
        # Transform to our response format
        platform_responses = []
        for i, platform in enumerate(platforms):
            platform_data = {
                "id": platform["id"],
                "name": platform["name"],
                "platform_type": platform["type"],
                "api_endpoint": f"https://api.{platform['id']}.com/v1",
                "settings": {
                    "supported_formats": platform["supported_formats"],
                    "max_post_length": 280 if platform["id"] == "weibo" else 1000,
                },
                "is_active": platform["status"] == "active",
                "description": f"Configuration for {platform['name']}",
                "user_id": current_user.username,
                "created_at": datetime.utcnow(),
                "updated_at": None,
                "last_tested": None,
                "connection_status": "unknown",
            }
            platform_responses.append(PlatformResponse(**platform_data))
        
        # Apply filters
        if platform_type:
            platform_responses = [p for p in platform_responses if p.platform_type == platform_type]
        
        if is_active is not None:
            platform_responses = [p for p in platform_responses if p.is_active == is_active]
        
        return platform_responses
        
    except Exception as e:
        logger.error(f"Failed to list platforms: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list platforms: {str(e)}"
        )


@router.post("/", response_model=PlatformResponse, status_code=status.HTTP_201_CREATED)
async def create_platform(
    platform_data: PlatformCreate,
    current_user: MockUser = Depends(get_current_active_user),
    platform_service=Depends(get_platform_service),
):
    """Create new platform configuration."""
    try:
        logger.info(f"Creating platform {platform_data.name} for user {current_user.username}")
        
        # Generate platform ID
        platform_id = platform_data.name.lower().replace(" ", "_")
        
        # Create platform configuration
        response_data = {
            "id": platform_id,
            "name": platform_data.name,
            "platform_type": platform_data.platform_type,
            "api_endpoint": platform_data.api_endpoint,
            "settings": platform_data.settings or {},
            "is_active": platform_data.is_active,
            "description": platform_data.description,
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": None,
            "last_tested": None,
            "connection_status": "unknown",
        }
        
        return PlatformResponse(**response_data)
        
    except Exception as e:
        logger.error(f"Failed to create platform: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create platform: {str(e)}"
        )


@router.get("/{platform_id}", response_model=PlatformResponse)
async def get_platform(
    platform_id: str,
    current_user: MockUser = Depends(get_current_active_user),
    platform_service=Depends(get_platform_service),
):
    """Get specific platform configuration."""
    try:
        # Mock implementation
        platforms = platform_service.get_platforms()
        
        # Find platform
        platform = next((p for p in platforms if p["id"] == platform_id), None)
        
        if not platform:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Platform not found"
            )
        
        # Transform to response format
        response_data = {
            "id": platform["id"],
            "name": platform["name"],
            "platform_type": platform["type"],
            "api_endpoint": f"https://api.{platform['id']}.com/v1",
            "settings": {
                "supported_formats": platform["supported_formats"],
                "max_post_length": 280 if platform["id"] == "weibo" else 1000,
            },
            "is_active": platform["status"] == "active",
            "description": f"Configuration for {platform['name']}",
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": None,
            "last_tested": datetime.utcnow(),
            "connection_status": "connected",
        }
        
        return PlatformResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get platform: {str(e)}"
        )


@router.put("/{platform_id}", response_model=PlatformResponse)
async def update_platform(
    platform_id: str,
    platform_update: PlatformUpdate,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Update existing platform configuration."""
    try:
        # Mock update
        updated_data = {
            "id": platform_id,
            "name": platform_update.name or f"Updated Platform {platform_id}",
            "platform_type": "social_media",
            "api_endpoint": platform_update.api_endpoint or f"https://api.{platform_id}.com/v1",
            "settings": platform_update.settings or {},
            "is_active": platform_update.is_active if platform_update.is_active is not None else True,
            "description": platform_update.description or f"Updated {platform_id}",
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "last_tested": None,
            "connection_status": "unknown",
        }
        
        return PlatformResponse(**updated_data)
        
    except Exception as e:
        logger.error(f"Failed to update platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update platform: {str(e)}"
        )


@router.delete("/{platform_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_platform(
    platform_id: str,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Delete platform configuration."""
    try:
        logger.info(f"Deleting platform {platform_id} for user {current_user.username}")
        
        # Mock deletion
        return None
        
    except Exception as e:
        logger.error(f"Failed to delete platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete platform: {str(e)}"
        )


@router.post("/{platform_id}/test", response_model=PlatformConnectionTest)
async def test_platform_connection(
    platform_id: str,
    current_user: MockUser = Depends(get_current_active_user),
    platform_service=Depends(get_platform_service),
):
    """Test platform connection."""
    try:
        logger.info(f"Testing connection to platform {platform_id} for user {current_user.username}")
        
        # Test connection using service
        result = platform_service.test_connection(platform_id)
        
        # Mock response time
        import random
        response_time = random.randint(50, 500)
        
        response_data = PlatformConnectionTest(
            platform_id=platform_id,
            status=result["status"],
            message=f"Successfully connected to {platform_id}",
            response_time_ms=response_time,
            tested_at=datetime.utcnow(),
        )
        
        return response_data
        
    except Exception as e:
        logger.error(f"Failed to test platform {platform_id}: {e}")
        
        response_data = PlatformConnectionTest(
            platform_id=platform_id,
            status="failed",
            message=f"Connection failed: {str(e)}",
            response_time_ms=None,
            tested_at=datetime.utcnow(),
        )
        
        return response_data


@router.post("/{platform_id}/credentials")
async def update_platform_credentials(
    platform_id: str,
    credentials: PlatformCredentials,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Update platform credentials."""
    try:
        logger.info(f"Updating credentials for platform {platform_id} for user {current_user.username}")
        
        # Mock credential update
        return {
            "platform_id": platform_id,
            "status": "updated",
            "updated_fields": ["api_key", "api_secret", "additional_config"],
            "updated_at": datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Failed to update credentials for platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update credentials: {str(e)}"
        )


@router.get("/types/available")
async def get_available_platform_types():
    """Get list of available platform types."""
    return {
        "platform_types": [
            {
                "type": "social_media",
                "name": "Social Media",
                "description": "Platforms like Weibo, Twitter, Facebook",
                "supported_features": ["text", "images", "videos", "hashtags"],
            },
            {
                "type": "forum",
                "name": "Forum",
                "description": "Discussion forums and Q&A platforms",
                "supported_features": ["text", "images", "links", "code"],
            },
            {
                "type": "video",
                "name": "Video Platform",
                "description": "Video sharing platforms like YouTube, BiliBili",
                "supported_features": ["videos", "thumbnails", "descriptions"],
            },
            {
                "type": "blog",
                "name": "Blog Platform",
                "description": "Personal or corporate blogs",
                "supported_features": ["articles", "images", "seo_tags"],
            },
            {
                "type": "news",
                "name": "News Platform",
                "description": "News aggregation and publishing",
                "supported_features": ["articles", "breaking_news", "categories"],
            },
            {
                "type": "email",
                "name": "Email Platform",
                "description": "Email newsletter and marketing platforms",
                "supported_features": ["newsletters", "templates", "segmentation"],
            },
        ]
    }


@router.post("/{platform_id}/activate")
async def activate_platform(
    platform_id: str,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Activate platform configuration."""
    try:
        logger.info(f"Activating platform {platform_id} for user {current_user.username}")
        
        return {
            "platform_id": platform_id,
            "status": "activated",
            "message": f"Platform {platform_id} has been activated",
            "activated_at": datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Failed to activate platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to activate platform: {str(e)}"
        )


@router.post("/{platform_id}/deactivate")
async def deactivate_platform(
    platform_id: str,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Deactivate platform configuration."""
    try:
        logger.info(f"Deactivating platform {platform_id} for user {current_user.username}")
        
        return {
            "platform_id": platform_id,
            "status": "deactivated",
            "message": f"Platform {platform_id} has been deactivated",
            "deactivated_at": datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Failed to deactivate platform {platform_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deactivate platform: {str(e)}"
        )