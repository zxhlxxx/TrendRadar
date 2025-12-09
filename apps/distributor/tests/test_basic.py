"""
Basic tests for the distributor backend application.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    """Test basic health check endpoint."""
    response = client.get("/health/")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_readiness_check():
    """Test readiness check endpoint."""
    response = client.get("/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "integrations" in data


def test_content_list():
    """Test content listing endpoint."""
    # This will use mock authentication
    response = client.get("/api/v1/content/")
    # Should return 401 for unauthenticated requests
    assert response.status_code == 401


def test_platforms_list():
    """Test platforms listing endpoint."""
    response = client.get("/api/v1/platforms/")
    # Should return 401 for unauthenticated requests
    assert response.status_code == 401


def test_stats_overview():
    """Test statistics overview endpoint."""
    response = client.get("/api/v1/stats/overview")
    # Should return 401 for unauthenticated requests
    assert response.status_code == 401


def test_invalid_endpoint():
    """Test that invalid endpoints return 404."""
    response = client.get("/invalid/endpoint")
    assert response.status_code == 404


def test_api_docs_available():
    """Test that API documentation is available in development."""
    response = client.get("/docs")
    assert response.status_code == 200


def test_redoc_available():
    """Test that ReDoc documentation is available in development."""
    response = client.get("/redoc")
    assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__])