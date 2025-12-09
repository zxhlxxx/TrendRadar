# TrendRadar Distributor Backend

A FastAPI-based backend service for multi-platform content distribution, part of the TrendRadar ecosystem.

## Overview

The Distributor Backend provides a RESTful API for managing content, platforms, publishing workflows, and analytics. It's designed to handle content distribution across multiple social media and content platforms like Weibo, Zhihu, Bilibili, and more.

## Features

### Core Functionality
- **Content Management**: Upload, create, update, and manage content (text, articles, videos, images)
- **Platform Integration**: Configure and manage connections to various social media and content platforms
- **Publishing Workflows**: Schedule and execute multi-platform publishing with bulk operations
- **Analytics & Statistics**: Comprehensive analytics for content performance and platform metrics
- **Authentication**: JWT-based authentication with mock user system for development

### Key Features
- ✅ Environment-driven configuration using Pydantic settings
- ✅ Mock integrations for development and testing
- ✅ Background task support for async operations
- ✅ Comprehensive API documentation with auto-generated docs
- ✅ CORS support for frontend integration
- ✅ Health check and monitoring endpoints
- ✅ Modular router architecture for easy extension

## Project Structure

```
apps/distributor/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Pydantic settings configuration
│   ├── db.py                   # Database session management
│   ├── dependencies.py         # Dependency injection and services
│   └── routers/
│       ├── __init__.py
│       ├── content.py          # Content management endpoints
│       ├── platforms.py        # Platform configuration endpoints
│       ├── publishing.py       # Publishing workflow endpoints
│       ├── stats.py            # Analytics and statistics endpoints
│       └── health.py           # Health check endpoints
├── requirements.txt            # Python dependencies
├── app.py                     # Uvicorn entry point
├── .env.example              # Environment variables template
└── README.md                 # This file
```

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip or uv package manager
- Redis (optional, for background tasks)
- PostgreSQL (optional, for production database)

### Installation

1. **Clone and setup environment:**
   ```bash
   cd apps/distributor
   
   # Using pip
   pip install -r requirements.txt
   
   # Or using uv (recommended)
   uv sync --group distributor
   ```

2. **Environment Configuration:**
   ```bash
   # Copy environment template
   cp .env.example .env
   
   # Edit .env file with your configuration
   # The app works with mock integrations by default
   ```

3. **Run the application:**
   ```bash
   # Using the direct entry point
   python app.py
   
   # Or using uvicorn directly
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   
   # Or with custom settings
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --env-file .env
   ```

4. **Access the application:**
   - API Documentation: http://localhost:8000/docs
   - ReDoc Documentation: http://localhost:8000/redoc
   - Health Check: http://localhost:8000/health

## Configuration

### Environment Variables

Key configuration options (see `.env.example` for all options):

#### Application Settings
- `ENVIRONMENT`: Application environment (development/staging/production)
- `DEBUG`: Enable debug mode
- `HOST`: Server host address
- `PORT`: Server port
- `SECRET_KEY`: JWT secret key for authentication

#### Database Settings
- `DATABASE_URL`: Database connection string (default: SQLite)
- `MOCK_DATABASE`: Use mock database (default: true for development)

#### Platform Settings
- `MOCK_PLATFORMS`: Use mock platform integrations (default: true)
- `PLATFORM_TIMEOUT`: API timeout for platform calls
- `MAX_RETRY_ATTEMPTS`: Maximum retry attempts for failed requests

#### AI Provider Settings
- `OPENAI_API_KEY`: OpenAI API key for content processing
- `ANTHROPIC_API_KEY`: Anthropic/Claude API key
- `MOCK_AI_PROVIDERS`: Use mock AI services (default: true)

### Mock Mode

The application runs in mock mode by default, which means:
- Mock database operations (no real database required)
- Mock platform integrations (no real API calls)
- Mock AI services (simulated responses)
- Mock authentication (predefined test users)

This allows the application to run immediately without external dependencies.

## API Endpoints

### Authentication
The API uses JWT authentication. For development, use the mock users:

```bash
# Get access token (mock)
curl -X POST http://localhost:8000/auth/login \\
  -H "Content-Type: application/x-www-form-urlencoded" \\
  -d "username=admin&password=password123"
```

### Core Endpoints

#### Health Check
- `GET /health` - Basic health check
- `GET /health/ready` - Readiness check with service status
- `GET /health/metrics` - Application metrics

#### Content Management
- `POST /api/v1/content/` - Create new content
- `POST /api/v1/content/upload` - Upload content file
- `GET /api/v1/content/` - List content with pagination
- `GET /api/v1/content/{id}` - Get specific content
- `PUT /api/v1/content/{id}` - Update content
- `DELETE /api/v1/content/{id}` - Delete content
- `POST /api/v1/content/{id}/duplicate` - Duplicate content

#### Platform Management
- `GET /api/v1/platforms/` - List configured platforms
- `POST /api/v1/platforms/` - Create platform configuration
- `GET /api/v1/platforms/{id}` - Get platform details
- `PUT /api/v1/platforms/{id}` - Update platform
- `DELETE /api/v1/platforms/{id}` - Delete platform
- `POST /api/v1/platforms/{id}/test` - Test platform connection
- `GET /api/v1/platforms/types/available` - Get available platform types

#### Publishing
- `POST /api/v1/publish/` - Publish content to platforms
- `GET /api/v1/publish/` - Get publish history
- `GET /api/v1/publish/{id}` - Get publish status
- `DELETE /api/v1/publish/{id}` - Cancel publish job
- `POST /api/v1/publish/{id}/retry` - Retry failed publish
- `POST /api/v1/publish/bulk` - Bulk publish multiple items
- `GET /api/v1/publish/schedules/active` - Get active schedules

#### Analytics & Statistics
- `GET /api/v1/stats/overview` - Analytics overview
- `GET /api/v1/stats/platforms/{id}` - Platform-specific stats
- `GET /api/v1/stats/content/{id}` - Content performance stats
- `GET /api/v1/stats/performance` - System performance metrics
- `GET /api/v1/stats/trends` - Trending insights
- `GET /api/v1/stats/reports/generate` - Generate analytics reports

## Development

### Mock Users

For development and testing, the following mock users are available:

| Username | Password | Email |
|----------|----------|-------|
| admin | password123 | admin@example.com |
| user | password123 | user@example.com |
| demo | password123 | demo@example.com |

### Adding New Endpoints

The application uses a modular router structure. To add new endpoints:

1. Create a new router file in `app/routers/`
2. Define your endpoints with appropriate Pydantic models
3. Import and register the router in `app/routers/__init__.py`
4. Register the router in `app/main.py`

### Testing with Mock Data

The application generates realistic mock data for:
- Content items with various types and statuses
- Platform configurations and connection tests
- Publishing history and schedules
- Analytics data and performance metrics

### Background Tasks

Background task processing is mocked but follows the structure for:
- Immediate content publishing
- Scheduled publishing
- Bulk operations
- Report generation

## Deployment

### Production Considerations

1. **Disable Mock Mode:**
   ```bash
   MOCK_PLATFORMS=false
   MOCK_AI_PROVIDERS=false
   MOCK_DATABASE=false
   ```

2. **Database Setup:**
   - Set up PostgreSQL or other production database
   - Run migrations using Alembic
   - Update `DATABASE_URL` accordingly

3. **Security:**
   - Change `SECRET_KEY` to a secure random value
   - Configure proper CORS origins
   - Set up SSL/TLS certificates

4. **Monitoring:**
   - Configure proper logging
   - Set up health check monitoring
   - Monitor API performance and error rates

### Docker Deployment

```dockerfile
# Example Dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment-Specific Configurations

- **Development**: Mock integrations, SQLite database, debug enabled
- **Staging**: Real integrations, test database, limited debugging
- **Production**: Full integrations, production database, security hardening

## Integration with TrendRadar

This backend service is designed to work with the TrendRadar ecosystem:
- Receives processed content from the main TrendRadar system
- Provides API for the TrendRadar frontend
- Can be extended to integrate with the MCP server for advanced analytics
- Supports the same configuration and deployment patterns as the main system

## Contributing

When contributing to the distributor backend:

1. Follow the existing code patterns and structure
2. Add appropriate Pydantic models for request/response
3. Include proper error handling and logging
4. Test with mock integrations before real integrations
5. Update documentation for new endpoints

## License

This project is part of the TrendRadar ecosystem and follows the same licensing terms.