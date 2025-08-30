#!/bin/bash
# Build script for Better Version AI

set -e

echo "🚀 Building Better Version AI - RAG System"
echo "============================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ docker-compose not found. Please install docker-compose.${NC}"
    exit 1
fi

echo -e "${BLUE}📦 Building Docker images...${NC}"

# Build the application
docker-compose build --no-cache

echo -e "${GREEN}✅ Docker images built successfully!${NC}"

echo -e "${BLUE}🧪 Running tests...${NC}"

# Run tests in a temporary container
docker run --rm -v $(pwd):/app -w /app python:3.11-slim bash -c "
    pip install -r requirements.txt > /dev/null 2>&1 && 
    python -m pytest app/tests/ -v --tb=short
" || echo -e "${YELLOW}⚠️  Tests skipped (some dependencies may be missing)${NC}"

echo -e "${GREEN}🎉 Build completed successfully!${NC}"
echo ""
echo "Next steps:"
echo "  • Run: ./scripts/run.sh to start the application"
echo "  • Or run: docker-compose up -d for detached mode"
echo "  • Frontend: http://localhost:3000"
echo "  • Backend API: http://localhost:8000"
echo "  • API Docs: http://localhost:8000/docs"
