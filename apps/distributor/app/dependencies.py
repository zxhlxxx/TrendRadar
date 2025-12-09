"""
Dependency injection for the application.
"""

import logging
from typing import Generator, Optional, Dict, Any
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import settings
from .db import get_db, MockSession

logger = logging.getLogger(__name__)

# Security schemes
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_background_tasks() -> Dict[str, Any]:
    """Mock background tasks manager for development."""
    return BackgroundTaskManager()


class BackgroundTaskManager:
    """Mock background tasks manager."""
    
    def add_task(self, func, *args, **kwargs):
        """Add a background task (mock)."""
        logger.info(f"Background task added: {func.__name__}")
        # In a real implementation, this would schedule the task
        return "mock_task_id"
    
    def add_task_with_callback(self, func, callback, *args, **kwargs):
        """Add a task with callback (mock)."""
        logger.info(f"Background task with callback: {func.__name__}")
        # Execute callback after task completion
        try:
            result = func(*args, **kwargs)
            if callback:
                callback(result)
        except Exception as e:
            logger.error(f"Background task failed: {e}")
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get task status (mock)."""
        return {
            "task_id": task_id,
            "status": "completed",
            "result": "Mock result",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
        }


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify and decode JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            credentials.credentials, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = {"username": username, **payload}
    except JWTError:
        raise credentials_exception
    
    return token_data


# Mock user authentication
class MockUser:
    """Mock user for development."""
    def __init__(self, username: str, email: str = None, full_name: str = None):
        self.username = username
        self.email = email or f"{username}@example.com"
        self.full_name = full_name or username.title()
        self.hashed_password = get_password_hash("password123")
        self.is_active = True
        self.is_superuser = False
        self.created_at = datetime.utcnow()


# Predefined mock users
MOCK_USERS = {
    "admin": MockUser("admin", "admin@example.com", "Admin User"),
    "user": MockUser("user", "user@example.com", "Regular User"),
    "demo": MockUser("demo", "demo@example.com", "Demo User"),
}


def authenticate_user(username: str, password: str) -> Optional[MockUser]:
    """Authenticate user (mock implementation)."""
    user = MOCK_USERS.get(username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_user(token_data: dict = Depends(verify_token)) -> MockUser:
    """Get current authenticated user."""
    username = token_data.get("username")
    if username not in MOCK_USERS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return MOCK_USERS[username]


def get_current_active_user(current_user: MockUser = Depends(get_current_user)) -> MockUser:
    """Get current active user."""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# Service dependencies
def get_platform_service():
    """Get platform service (mock)."""
    return MockPlatformService()


def get_content_service():
    """Get content service (mock)."""
    return MockContentService()


def get_publish_service():
    """Get publishing service (mock)."""
    return MockPublishService()


class MockPlatformService:
    """Mock platform service."""
    
    def get_platforms(self):
        return [
            {
                "id": "weibo",
                "name": "微博",
                "type": "social_media",
                "status": "active",
                "supported_formats": ["text", "image", "video"],
            },
            {
                "id": "zhihu",
                "name": "知乎",
                "type": "forum",
                "status": "active", 
                "supported_formats": ["text", "image"],
            },
            {
                "id": "bilibili",
                "name": "B站",
                "type": "video",
                "status": "active",
                "supported_formats": ["video", "text"],
            },
        ]
    
    def test_connection(self, platform_id: str):
        return {"status": "success", "platform": platform_id}


class MockContentService:
    """Mock content service."""
    
    def create_content(self, title: str, content: str, content_type: str, user_id: str):
        return {
            "id": "mock_content_id",
            "title": title,
            "content": content,
            "content_type": content_type,
            "user_id": user_id,
            "created_at": datetime.utcnow().isoformat(),
        }
    
    def get_content(self, content_id: str):
        return {
            "id": content_id,
            "title": "Mock Content",
            "content": "This is mock content",
            "content_type": "text",
            "status": "draft",
        }


class MockPublishService:
    """Mock publishing service."""
    
    def publish_immediate(self, content_id: str, platform_ids: list, schedule_time: str = None):
        return {
            "publish_id": "mock_publish_id",
            "content_id": content_id,
            "platforms": platform_ids,
            "status": "pending",
            "schedule_time": schedule_time,
            "created_at": datetime.utcnow().isoformat(),
        }
    
    def get_publish_history(self, user_id: str, limit: int = 10):
        return [
            {
                "id": f"publish_{i}",
                "content_id": f"content_{i}",
                "status": "completed",
                "platforms": ["weibo", "zhihu"],
                "created_at": (datetime.utcnow() - timedelta(days=i)).isoformat(),
            }
            for i in range(min(limit, 5))
        ]