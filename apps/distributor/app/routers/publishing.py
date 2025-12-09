"""
Router for publishing workflow endpoints.
"""

import logging
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks

from ..dependencies import (
    get_publish_service,
    get_current_active_user,
    get_background_tasks,
    MockUser
)

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic models
from pydantic import BaseModel, Field


class PublishTarget(BaseModel):
    """Model for a publishing target platform."""
    platform_id: str = Field(..., min_length=1)
    platform_config: Optional[Dict[str, Any]] = Field(default_factory=dict)
    custom_message: Optional[str] = Field(None, max_length=1000)
    publish_settings: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ScheduleConfig(BaseModel):
    """Model for scheduling configuration."""
    schedule_type: str = Field(..., regex="^(immediate|scheduled|recurring)$")
    schedule_time: Optional[datetime] = None
    timezone: str = Field(default="UTC")
    recurring_config: Optional[Dict[str, Any]] = None  # For recurring schedules


class PublishRequest(BaseModel):
    """Model for publish request."""
    content_id: str = Field(..., min_length=1)
    targets: List[PublishTarget] = Field(..., min_items=1)
    schedule: Optional[ScheduleConfig] = None
    force_republish: bool = False
    priority: str = Field(default="normal", regex="^(low|normal|high|urgent)$")
    notification_settings: Optional[Dict[str, Any]] = Field(default_factory=dict)


class PublishResponse(BaseModel):
    """Model for publish response."""
    publish_id: str
    content_id: str
    status: str
    total_targets: int
    successful_targets: int
    failed_targets: int
    schedule_time: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]
    targets: List[Dict[str, Any]]
    error_details: Optional[List[Dict[str, Any]]] = None


class PublishHistoryResponse(BaseModel):
    """Model for publish history response."""
    id: str
    content_id: str
    content_title: str
    status: str
    total_targets: int
    successful_targets: int
    failed_targets: int
    platforms: List[str]
    schedule_time: Optional[datetime]
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]


@router.post("/", response_model=PublishResponse, status_code=status.HTTP_201_CREATED)
async def publish_content(
    publish_request: PublishRequest,
    background_tasks: Dict[str, Any] = Depends(get_background_tasks),
    current_user: MockUser = Depends(get_current_active_user),
    publish_service=Depends(get_publish_service),
):
    """Publish content to specified platforms."""
    try:
        logger.info(f"Publishing content {publish_request.content_id} for user {current_user.username}")
        
        # Validate schedule configuration
        if publish_request.schedule:
            if publish_request.schedule.schedule_type == "scheduled":
                if not publish_request.schedule.schedule_time:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="Schedule time is required for scheduled publishing"
                    )
                if publish_request.schedule.schedule_time <= datetime.utcnow():
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="Schedule time must be in the future"
                    )
        
        # Create publish record
        publish_result = publish_service.publish_immediate(
            content_id=publish_request.content_id,
            platform_ids=[target.platform_id for target in publish_request.targets],
            schedule_time=publish_request.schedule.schedule_time.isoformat() 
                if publish_request.schedule and publish_request.schedule.schedule_time else None
        )
        
        # Simulate background processing
        if publish_request.schedule and publish_request.schedule.schedule_type == "immediate":
            # Schedule background task for immediate publishing
            background_tasks.add_task(
                process_immediate_publish,
                publish_result["publish_id"],
                publish_request.targets,
                current_user.username
            )
        else:
            # For scheduled publishing, add to scheduler
            background_tasks.add_task(
                schedule_publish_job,
                publish_result["publish_id"],
                publish_request.schedule.schedule_time,
                publish_request.targets,
                current_user.username
            )
        
        # Build response
        response_data = {
            "publish_id": publish_result["publish_id"],
            "content_id": publish_request.content_id,
            "status": "scheduled" if publish_request.schedule else "pending",
            "total_targets": len(publish_request.targets),
            "successful_targets": 0,
            "failed_targets": 0,
            "schedule_time": publish_request.schedule.schedule_time if publish_request.schedule else None,
            "created_at": datetime.utcnow(),
            "updated_at": None,
            "targets": [
                {
                    "platform_id": target.platform_id,
                    "status": "pending",
                    "custom_message": target.custom_message,
                }
                for target in publish_request.targets
            ],
            "error_details": [],
        }
        
        return PublishResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to publish content {publish_request.content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish content: {str(e)}"
        )


@router.get("/", response_model=List[PublishHistoryResponse])
async def get_publish_history(
    page: int = 1,
    size: int = 10,
    status: Optional[str] = None,
    platform_id: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    current_user: MockUser = Depends(get_current_active_user),
    publish_service=Depends(get_publish_service),
):
    """Get publish history with filtering."""
    try:
        # Get publish history from service
        history = publish_service.get_publish_history(current_user.username, limit=50)
        
        # Apply filters
        if status:
            history = [h for h in history if h["status"] == status]
        
        if platform_id:
            history = [h for h in history if platform_id in h.get("platforms", [])]
        
        if date_from:
            history = [h for h in history 
                      if datetime.fromisoformat(h["created_at"]) >= date_from]
        
        if date_to:
            history = [h for h in history 
                      if datetime.fromisoformat(h["created_at"]) <= date_to]
        
        # Apply pagination
        total = len(history)
        pages = (total + size - 1) // size
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_history = history[start_idx:end_idx]
        
        # Transform to response format
        response_items = []
        for item in paginated_history:
            response_item = PublishHistoryResponse(
                id=item["id"],
                content_id=item["content_id"],
                content_title=f"Content {item['content_id']}",
                status=item["status"],
                total_targets=len(item.get("platforms", [])),
                successful_targets=len(item.get("platforms", [])) // 2,
                failed_targets=len(item.get("platforms", [])) // 3,
                platforms=item.get("platforms", []),
                schedule_time=None,
                created_at=datetime.fromisoformat(item["created_at"]),
                completed_at=None,
                error_message=None,
            )
            response_items.append(response_item)
        
        return {
            "items": response_items,
            "total": total,
            "page": page,
            "size": size,
            "pages": pages,
        }
        
    except Exception as e:
        logger.error(f"Failed to get publish history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get publish history: {str(e)}"
        )


@router.get("/{publish_id}", response_model=PublishResponse)
async def get_publish_status(
    publish_id: str,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Get detailed status of a specific publish job."""
    try:
        # Mock publish status
        publish_data = {
            "publish_id": publish_id,
            "content_id": f"content_{publish_id}",
            "status": "completed",
            "total_targets": 3,
            "successful_targets": 2,
            "failed_targets": 1,
            "schedule_time": datetime.utcnow() - timedelta(hours=1),
            "created_at": datetime.utcnow() - timedelta(hours=2),
            "updated_at": datetime.utcnow() - timedelta(minutes=30),
            "targets": [
                {
                    "platform_id": "weibo",
                    "status": "completed",
                    "published_url": f"https://weibo.com/post/{publish_id}_weibo",
                    "published_at": datetime.utcnow() - timedelta(minutes=45),
                },
                {
                    "platform_id": "zhihu",
                    "status": "completed",
                    "published_url": f"https://zhihu.com/question/{publish_id}_zhihu",
                    "published_at": datetime.utcnow() - timedelta(minutes=30),
                },
                {
                    "platform_id": "bilibili",
                    "status": "failed",
                    "error_message": "Rate limit exceeded",
                    "failed_at": datetime.utcnow() - timedelta(minutes=20),
                },
            ],
            "error_details": [
                {
                    "platform_id": "bilibili",
                    "error_code": "RATE_LIMIT",
                    "error_message": "Rate limit exceeded",
                    "retry_after": datetime.utcnow() + timedelta(minutes=10),
                }
            ],
        }
        
        return PublishResponse(**publish_data)
        
    except Exception as e:
        logger.error(f"Failed to get publish status {publish_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get publish status: {str(e)}"
        )


@router.delete("/{publish_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_publish(
    publish_id: str,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Cancel a pending publish job."""
    try:
        logger.info(f"Cancelling publish job {publish_id} for user {current_user.username}")
        
        # Mock cancellation
        return None
        
    except Exception as e:
        logger.error(f"Failed to cancel publish {publish_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel publish: {str(e)}"
        )


@router.post("/{publish_id}/retry")
async def retry_publish(
    publish_id: str,
    failed_platforms_only: bool = True,
    current_user: MockUser = Depends(get_current_active_user),
):
    """Retry a failed publish job."""
    try:
        logger.info(f"Retrying publish job {publish_id} for user {current_user.username}")
        
        # Mock retry
        return {
            "publish_id": publish_id,
            "retry_id": f"retry_{publish_id}",
            "status": "scheduled",
            "message": "Publish job has been queued for retry",
            "retry_at": datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Failed to retry publish {publish_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry publish: {str(e)}"
        )


@router.post("/bulk")
async def bulk_publish(
    publish_requests: List[PublishRequest],
    background_tasks: Dict[str, Any] = Depends(get_background_tasks),
    current_user: MockUser = Depends(get_current_active_user),
):
    """Bulk publish multiple content items."""
    try:
        logger.info(f"Bulk publishing {len(publish_requests)} items for user {current_user.username}")
        
        results = []
        for i, request in enumerate(publish_requests):
            # Add background task for each publish
            background_tasks.add_task(
                process_bulk_publish,
                request,
                current_user.username,
                i
            )
            
            results.append({
                "request_index": i,
                "content_id": request.content_id,
                "status": "queued",
                "estimated_completion": (datetime.utcnow() + timedelta(minutes=i*5)).isoformat(),
            })
        
        return {
            "bulk_publish_id": f"bulk_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            "total_requests": len(publish_requests),
            "queued_requests": len(publish_requests),
            "results": results,
            "message": "All publish requests have been queued for processing",
        }
        
    except Exception as e:
        logger.error(f"Failed to bulk publish: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to bulk publish: {str(e)}"
        )


@router.get("/schedules/active")
async def get_active_schedules(
    current_user: MockUser = Depends(get_current_active_user),
):
    """Get active scheduled publishing jobs."""
    try:
        # Mock active schedules
        schedules = [
            {
                "schedule_id": "schedule_1",
                "content_id": "content_123",
                "platforms": ["weibo", "zhihu"],
                "schedule_time": datetime.utcnow() + timedelta(hours=2),
                "recurring_pattern": None,
                "status": "active",
                "created_at": datetime.utcnow() - timedelta(days=1),
            },
            {
                "schedule_id": "schedule_2",
                "content_id": "content_456",
                "platforms": ["bilibili"],
                "schedule_time": datetime.utcnow() + timedelta(days=1),
                "recurring_pattern": {
                    "type": "daily",
                    "time": "09:00",
                    "days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
                },
                "status": "active",
                "created_at": datetime.utcnow() - timedelta(days=7),
            },
        ]
        
        return {"active_schedules": schedules}
        
    except Exception as e:
        logger.error(f"Failed to get active schedules: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get active schedules: {str(e)}"
        )


# Background task functions (mock implementations)
async def process_immediate_publish(publish_id: str, targets: List[PublishTarget], user_id: str):
    """Process immediate publish in background."""
    logger.info(f"Processing immediate publish {publish_id} for user {user_id}")
    # Mock processing logic
    await asyncio.sleep(1)
    logger.info(f"Completed immediate publish {publish_id}")


async def schedule_publish_job(publish_id: str, schedule_time: datetime, targets: List[PublishTarget], user_id: str):
    """Schedule publish job for later execution."""
    logger.info(f"Scheduling publish {publish_id} for {schedule_time} for user {user_id}")
    # Mock scheduling logic
    await asyncio.sleep(0.1)


async def process_bulk_publish(request: PublishRequest, user_id: str, index: int):
    """Process bulk publish item in background."""
    logger.info(f"Processing bulk publish item {index} for user {user_id}")
    # Mock processing logic
    await asyncio.sleep(2)