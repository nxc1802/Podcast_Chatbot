#!/bin/bash
# Run script for Better Version AI

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "🚀 Starting Better Version AI - RAG System"
echo "==========================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Check if images exist
if ! docker images | grep -q "youtube_scrape"; then
    echo -e "${YELLOW}⚠️  Docker images not found. Building first...${NC}"
    ./scripts/build.sh
fi

echo -e "${BLUE}🐳 Starting services with Docker Compose...${NC}"

# Stop any existing containers
docker-compose down > /dev/null 2>&1 || true

# Start services
docker-compose up -d

echo -e "${GREEN}✅ Services started successfully!${NC}"

# Wait for services to be ready
echo -e "${BLUE}⏳ Waiting for services to be ready...${NC}"

# Wait for backend
echo -n "   Backend: "
for i in {1..30}; do
    if curl -s http://localhost:8000/api/v1/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Ready${NC}"
        break
    fi
    echo -n "."
    sleep 1
    if [ $i -eq 30 ]; then
        echo -e "${RED}❌ Timeout${NC}"
    fi
done

# Wait for frontend
echo -n "   Frontend: "
for i in {1..15}; do
    if curl -s http://localhost:3000 > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Ready${NC}"
        break
    fi
    echo -n "."
    sleep 1
    if [ $i -eq 15 ]; then
        echo -e "${RED}❌ Timeout${NC}"
    fi
done

echo ""
echo -e "${GREEN}🎉 Better Version AI is running!${NC}"
echo ""
echo "Access points:"
echo -e "  🌐 Frontend:  ${BLUE}http://localhost:3000${NC}"
echo -e "  🔧 Backend:   ${BLUE}http://localhost:8000${NC}"
echo -e "  📚 API Docs:  ${BLUE}http://localhost:8000/docs${NC}"
echo ""
echo "Useful commands:"
echo "  • View logs:      docker-compose logs -f"
echo "  • Stop services:  docker-compose down"
echo "  • Restart:        docker-compose restart"
echo "  • Backend logs:   docker-compose logs -f backend"
echo "  • Frontend logs:  docker-compose logs -f frontend"
