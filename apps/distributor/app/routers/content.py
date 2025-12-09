"""
Router for content management endpoints.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import JSONResponse

from ..dependencies import (
    get_db, 
    get_current_active_user, 
    get_content_service,
    MockUser
)
from ..db import MockSession
from ..config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic models for request/response
from pydantic import BaseModel, Field


class ContentCreate(BaseModel):
    """Model for creating content."""
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    content_type: str = Field(..., regex="^(text|article|video|audio|image)$")
    description: Optional[str] = Field(None, max_length=500)
    tags: List[str] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ContentUpdate(BaseModel):
    """Model for updating content."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class ContentResponse(BaseModel):
    """Model for content response."""
    id: str
    title: str
    content: str
    content_type: str
    description: Optional[str]
    tags: List[str]
    status: str
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime]
    metadata: Dict[str, Any]


class ContentListResponse(BaseModel):
    """Model for content list response."""
    items: List[ContentResponse]
    total: int
    page: int
    size: int
    pages: int


@router.post("/", response_model=ContentResponse, status_code=status.HTTP_201_CREATED)
async def create_content(
    content_data: ContentCreate,
    current_user: MockUser = Depends(get_current_active_user),
    content_service=Depends(get_content_service),
):
    """Create new content."""
    try:
        logger.info(f"Creating content: {content_data.title} for user {current_user.username}")
        
        # Create content using service
        content = content_service.create_content(
            title=content_data.title,
            content=content_data.content,
            content_type=content_data.content_type,
            user_id=current_user.username
        )
        
        # Add additional fields
        content.update({
            "description": content_data.description,
            "tags": content_data.tags,
            "status": "draft",
            "metadata": content_data.metadata,
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": None,
        })
        
        return ContentResponse(**content)
        
    except Exception as e:
        logger.error(f"Failed to create content: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create content: {str(e)}"
        )


@router.post("/upload", response_model=ContentResponse, status_code=status.HTTP_201_CREATED)
async def upload_content(
    title: str = Form(..., min_length=1, max_length=200),
    content_type: str = Form(..., regex="^(text|article|video|audio|image)$"),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: MockUser = Depends(get_current_active_user),
    content_service=Depends(get_content_service),
):
    """Upload content file."""
    try:
        # Validate file size
        if file.size and file.size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE} bytes"
            )
        
        # Validate content type
        if file.content_type not in settings.ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported content type: {file.content_type}"
            )
        
        # Read file content
        content = await file.read()
        
        # Convert content to string (for text files) or base64 for binary
        if file.content_type.startswith("text/"):
            content_str = content.decode("utf-8")
        else:
            # For binary files, return base64 encoded string
            import base64
            content_str = base64.b64encode(content).decode("utf-8")
        
        # Parse tags
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
        
        # Create content
        result = content_service.create_content(
            title=title,
            content=content_str,
            content_type=content_type,
            user_id=current_user.username
        )
        
        # Add metadata about the upload
        result.update({
            "description": description,
            "tags": tag_list,
            "status": "uploaded",
            "file_name": file.filename,
            "file_size": file.size,
            "content_type": file.content_type,
            "metadata": {
                "original_filename": file.filename,
                "upload_size": file.size,
                "upload_type": file.content_type,
            },
            "created_at": datetime.utcnow(),
            "updated_at": None,
        })
        
        return ContentResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload content: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload content: {str(e)}"
        )


@router.get("/", response_model=ContentListResponse)
async def list_content(
    page: int = 1,
    size: int = 10,
    status: Optional[str] = None,
    content_type: Optional[str] = None,
    current_user: MockUser = Depends(get_current_active_user),
    db: MockSession = Depends(get_db),
):
    """List user's content with pagination and filters."""
    try:
        # Mock implementation - in real app would query database
        all_content = [
            {
                "id": f"content_{i}",
                "title": f"Sample Content {i}",
                "content": f"This is sample content number {i}",
                "content_type": "text" if i % 2 == 0 else "article",
                "description": f"Description for content {i}",
                "tags": [f"tag{i}", "sample"],
                "status": "draft" if i % 3 == 0 else "published",
                "user_id": current_user.username,
                "created_at": datetime.utcnow(),
                "updated_at": None,
                "metadata": {},
            }
            for i in range(1, 21)  # 20 mock items
        ]
        
        # Apply filters
        if status:
            all_content = [c for c in all_content if c["status"] == status]
        
        if content_type:
            all_content = [c for c in all_content if c["content_type"] == content_type]
        
        # Apply pagination
        total = len(all_content)
        pages = (total + size - 1) // size
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        
        paginated_content = all_content[start_idx:end_idx]
        
        return ContentListResponse(
            items=[ContentResponse(**item) for item in paginated_content],
            total=total,
            page=page,
            size=size,
            pages=pages,
        )
        
    except Exception as e:
        logger.error(f"Failed to list content: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list content: {str(e)}"
        )


@router.get("/{content_id}", response_model=ContentResponse)
async def get_content(
    content_id: str,
    current_user: MockUser = Depends(get_current_active_user),
    content_service=Depends(get_content_service),
):
    """Get specific content by ID."""
    try:
        content = content_service.get_content(content_id)
        
        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Content not found"
            )
        
        # Mock additional fields
        content.update({
            "description": f"Description for {content_id}",
            "tags": ["sample", "test"],
            "status": "draft",
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": None,
            "metadata": {},
        })
        
        return ContentResponse(**content)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get content: {str(e)}"
        )


@router.put("/{content_id}", response_model=ContentResponse)
async def update_content(
    content_id: str,
    content_update: ContentUpdate,
    current_user: MockUser = Depends(get_current_active_user),
    db: MockSession = Depends(get_db),
):
    """Update existing content."""
    try:
        # Mock update - in real app would update in database
        updated_content = {
            "id": content_id,
            "title": content_update.title or f"Updated Content {content_id}",
            "content": content_update.content or f"Updated content for {content_id}",
            "content_type": "text",
            "description": content_update.description,
            "tags": content_update.tags or ["updated", "content"],
            "status": "draft",
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "metadata": content_update.metadata or {},
        }
        
        return ContentResponse(**updated_content)
        
    except Exception as e:
        logger.error(f"Failed to update content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update content: {str(e)}"
        )


@router.delete("/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content(
    content_id: str,
    current_user: MockUser = Depends(get_current_active_user),
    db: MockSession = Depends(get_db),
):
    """Delete content."""
    try:
        # Mock deletion - in real app would delete from database
        logger.info(f"Deleting content {content_id} for user {current_user.username}")
        
        return JSONResponse(
            status_code=status.HTTP_204_NO_CONTENT,
            content=None
        )
        
    except Exception as e:
        logger.error(f"Failed to delete content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete content: {str(e)}"
        )


@router.post("/{content_id}/duplicate", response_model=ContentResponse)
async def duplicate_content(
    content_id: str,
    title: Optional[str] = None,
    current_user: MockUser = Depends(get_current_active_user),
    content_service=Depends(get_content_service),
):
    """Duplicate existing content."""
    try:
        # Get original content
        original = content_service.get_content(content_id)
        
        if not original:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Original content not found"
            )
        
        # Create duplicate
        new_title = title or f"{original['title']} (Copy)"
        duplicate = content_service.create_content(
            title=new_title,
            content=original['content'],
            content_type=original['content_type'],
            user_id=current_user.username
        )
        
        # Add metadata for duplicate
        duplicate.update({
            "description": f"Duplicate of {content_id}",
            "tags": ["duplicate"],
            "status": "draft",
            "user_id": current_user.username,
            "created_at": datetime.utcnow(),
            "updated_at": None,
            "metadata": {"duplicate_of": content_id},
        })
        
        return ContentResponse(**duplicate)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to duplicate content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to duplicate content: {str(e)}"
        )