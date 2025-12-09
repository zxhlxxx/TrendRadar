#!/bin/bash

# TrendRadar Distributor Backend Startup Script

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if we're in the right directory
if [ ! -f "app.py" ] || [ ! -d "app" ]; then
    print_error "Please run this script from the apps/distributor directory"
    exit 1
fi

print_status "Starting TrendRadar Distributor Backend..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
required_version="3.10"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    print_error "Python $required_version or higher is required. Found: $python_version"
    exit 1
fi

print_success "Python version check passed: $python_version"

# Check if virtual environment exists
if [ ! -d "../.venv" ]; then
    print_warning "Virtual environment not found. Please ensure dependencies are installed."
    print_status "You can install dependencies with:"
    print_status "  pip install -r requirements.txt"
    print_status "  # or"
    print_status "  uv sync --group distributor"
fi

# Set environment variables
export PYTHONPATH="$(pwd):$PYTHONPATH"
export ENVIRONMENT=${ENVIRONMENT:-"development"}
export DEBUG=${DEBUG:-"true"}

# Load environment file if it exists
if [ -f ".env" ]; then
    print_status "Loading environment configuration from .env"
    export $(grep -v '^#' .env | xargs)
else
    print_warning ".env file not found. Using default configuration."
    print_status "Copy .env.example to .env and customize as needed"
fi

# Check required dependencies
print_status "Checking required dependencies..."

python3 -c "
import sys
missing_deps = []
try:
    import fastapi
    print('  ✓ FastAPI')
except ImportError:
    missing_deps.append('fastapi')
    print('  ✗ FastAPI')

try:
    import uvicorn
    print('  ✓ Uvicorn')
except ImportError:
    missing_deps.append('uvicorn')
    print('  ✗ Uvicorn')

try:
    import pydantic
    print('  ✓ Pydantic')
except ImportError:
    missing_deps.append('pydantic')
    print('  ✗ Pydantic')

if missing_deps:
    print(f'\\nMissing dependencies: {missing_deps}')
    print('Install with: pip install -r requirements.txt')
    sys.exit(1)
"

if [ $? -ne 0 ]; then
    print_error "Missing dependencies. Please install requirements.txt first."
    exit 1
fi

print_success "All dependencies are available"

# Create necessary directories
mkdir -p logs
mkdir -p data

# Set default values if not provided
HOST=${HOST:-"0.0.0.0"}
PORT=${PORT:-8000}
LOG_LEVEL=${LOG_LEVEL:-"info"}

print_status "Configuration:"
print_status "  Host: $HOST"
print_status "  Port: $PORT"
print_status "  Environment: $ENVIRONMENT"
print_status "  Debug: $DEBUG"
print_status "  Log Level: $LOG_LEVEL"

# Test database connectivity (mock)
print_status "Testing application startup..."
python3 -c "
from app.main import app
print('✓ FastAPI application initialized successfully')
print('✓ All routers registered')
print('✓ Dependencies loaded')
"

if [ $? -ne 0 ]; then
    print_error "Application startup test failed"
    exit 1
fi

print_success "Application ready to start"

# Start the application
print_status "Starting uvicorn server..."

if [ "$ENVIRONMENT" = "development" ]; then
    print_status "Running in development mode with auto-reload"
    uvicorn app.main:app \
        --host $HOST \
        --port $PORT \
        --reload \
        --log-level $LOG_LEVEL \
        --access-log
else
    print_status "Running in production mode"
    uvicorn app.main:app \
        --host $HOST \
        --port $PORT \
        --workers 1 \
        --log-level $LOG_LEVEL
fi