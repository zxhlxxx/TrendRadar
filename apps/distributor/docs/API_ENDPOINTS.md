# API Endpoints Summary

## Authentication
```
POST /auth/login         # Mock authentication (username: admin, password: password123)
GET  /auth/me           # Get current user info
POST /auth/logout        # Logout
```

## Health Check
```
GET  /health/            # Basic health check
GET  /health/ready       # Readiness check with service status  
GET  /health/metrics     # Application metrics
```

## Content Management
```
POST   /api/v1/content/           # Create new content
POST   /api/v1/content/upload     # Upload content file
GET    /api/v1/content/           # List content (paginated)
GET    /api/v1/content/{id}       # Get specific content
PUT    /api/v1/content/{id}       # Update content
DELETE /api/v1/content/{id}       # Delete content
POST   /api/v1/content/{id}/duplicate  # Duplicate content
```

## Platform Management
```
GET    /api/v1/platforms/                 # List platforms
POST   /api/v1/platforms/                 # Create platform
GET    /api/v1/platforms/{id}             # Get platform details
PUT    /api/v1/platforms/{id}             # Update platform
DELETE /api/v1/platforms/{id}             # Delete platform
POST   /api/v1/platforms/{id}/test        # Test platform connection
POST   /api/v1/platforms/{id}/credentials # Update credentials
GET    /api/v1/platforms/types/available  # Get platform types
POST   /api/v1/platforms/{id}/activate    # Activate platform
POST   /api/v1/platforms/{id}/deactivate  # Deactivate platform
```

## Publishing Workflows
```
POST   /api/v1/publish/              # Publish content
GET    /api/v1/publish/              # Get publish history
GET    /api/v1/publish/{id}          # Get publish status
DELETE /api/v1/publish/{id}          # Cancel publish job
POST   /api/v1/publish/{id}/retry    # Retry failed publish
POST   /api/v1/publish/bulk          # Bulk publish
GET    /api/v1/publish/schedules/active  # Get active schedules
```

## Analytics & Statistics
```
GET  /api/v1/stats/overview            # Analytics overview
GET  /api/v1/stats/platforms/{id}      # Platform statistics
GET  /api/v1/stats/content/{id}        # Content statistics
GET  /api/v1/stats/performance         # Performance metrics
GET  /api/v1/stats/trends              # Trending insights
GET  /api/v1/stats/reports/generate    # Generate reports
```

## Example Usage

### Create Content
```bash
curl -X POST "http://localhost:8000/api/v1/content/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Article",
    "content": "Article content here...",
    "content_type": "article",
    "description": "Article description",
    "tags": ["tech", "news"]
  }'
```

### Publish Content
```bash
curl -X POST "http://localhost:8000/api/v1/publish/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "content_id": "content_123",
    "targets": [
      {"platform_id": "weibo", "custom_message": "Check this out!"},
      {"platform_id": "zhihu"}
    ],
    "schedule": {
      "schedule_type": "immediate"
    }
  }'
```

### Get Statistics
```bash
curl -X GET "http://localhost:8000/api/v1/stats/overview?period=7d" \
  -H "Authorization: Bearer <token>"
```