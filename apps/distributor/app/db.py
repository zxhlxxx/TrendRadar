"""
Database configuration and session management.
"""

import logging
from typing import Generator
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base

from .config import settings

logger = logging.getLogger(__name__)

# Base for all models
Base = declarative_base()

# Database engine
engine = None
SessionLocal = None


def init_db():
    """Initialize database connection and create tables."""
    global engine, SessionLocal
    
    if settings.MOCK_DATABASE:
        logger.info("Using mock database - no actual database connection")
        return
    
    try:
        # Create database engine
        engine = create_engine(
            settings.DATABASE_URL,
            echo=settings.DATABASE_ECHO,
            pool_pre_ping=True,
            pool_recycle=300,
        )
        
        # Create session factory
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session."""
    if settings.MOCK_DATABASE:
        # For mock mode, return a mock session
        yield MockSession()
        return
    
    if not SessionLocal:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class MockSession:
    """Mock database session for development/testing."""
    
    def __init__(self):
        self.data = {}
        self.committed = False
    
    def add(self, obj):
        """Mock add operation."""
        pass
    
    def commit(self):
        """Mock commit operation."""
        self.committed = True
    
    def rollback(self):
        """Mock rollback operation."""
        pass
    
    def close(self):
        """Mock close operation."""
        pass
    
    def query(self, *args, **kwargs):
        """Mock query operation."""
        return MockQuery()
    
    def execute(self, *args, **kwargs):
        """Mock execute operation."""
        return MockResult()


class MockQuery:
    """Mock query object."""
    
    def filter(self, *args, **kwargs):
        return self
    
    def filter_by(self, *args, **kwargs):
        return self
    
    def all(self):
        return []
    
    def first(self):
        return None
    
    def count(self):
        return 0
    
    def order_by(self, *args, **kwargs):
        return self
    
    def limit(self, *args, **kwargs):
        return self
    
    def offset(self, *args, **kwargs):
        return self


class MockResult:
    """Mock SQLAlchemy result."""
    
    def scalar_one(self):
        return None
    
    def scalar_one_or_none(self):
        return None
    
    def scalars(self):
        return MockQuery()
    
    def fetchall(self):
        return []
    
    def fetchone(self):
        return None