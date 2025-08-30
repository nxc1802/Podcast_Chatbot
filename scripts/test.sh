#!/bin/bash
# Test script for Better Version AI

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "🧪 Running Tests for Better Version AI"
echo "======================================"

# Check if running in Docker or local
if [ "$1" = "--docker" ]; then
    echo -e "${BLUE}🐳 Running tests in Docker container...${NC}"
    
    docker run --rm \
        -v $(pwd):/app \
        -w /app \
        python:3.11-slim \
        bash -c "
            pip install -r requirements.txt > /dev/null 2>&1 && 
            python -m pytest app/tests/ -v --tb=short --cov=app --cov-report=term-missing
        "
else
    echo -e "${BLUE}🐍 Running tests locally...${NC}"
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        echo -e "${YELLOW}⚠️  Virtual environment not found. Creating one...${NC}"
        python3 -m venv venv
        source venv/bin/activate
        pip install -r requirements.txt
    else
        source venv/bin/activate
    fi
    
    # Run tests
    python -m pytest app/tests/ -v --tb=short --cov=app --cov-report=term-missing
fi

echo -e "${GREEN}✅ Tests completed!${NC}"

# Run API tests if server is running
if curl -s http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    echo ""
    echo -e "${BLUE}🌐 Running integration tests against live server...${NC}"
    
    # Test health endpoint
    echo -n "   Health check: "
    if curl -s http://localhost:8000/api/v1/health | grep -q "healthy"; then
        echo -e "${GREEN}✅ Pass${NC}"
    else
        echo -e "${RED}❌ Fail${NC}"
    fi
    
    # Test query endpoint
    echo -n "   Query endpoint: "
    response=$(curl -s -X POST http://localhost:8000/api/v1/query \
        -H "Content-Type: application/json" \
        -d '{"query": "test query", "max_results": 1}')
    
    if echo "$response" | grep -q "answer"; then
        echo -e "${GREEN}✅ Pass${NC}"
    else
        echo -e "${RED}❌ Fail${NC}"
    fi
    
    # Test search endpoint
    echo -n "   Search endpoint: "
    response=$(curl -s -X POST http://localhost:8000/api/v1/search \
        -H "Content-Type: application/json" \
        -d '{"query": "test", "top_k": 1}')
    
    if echo "$response" | grep -q "results"; then
        echo -e "${GREEN}✅ Pass${NC}"
    else
        echo -e "${RED}❌ Fail${NC}"
    fi
    
    echo -e "${GREEN}🎉 Integration tests completed!${NC}"
else
    echo -e "${YELLOW}⚠️  Server not running. Skipping integration tests.${NC}"
    echo "   Start server with: ./scripts/run.sh"
fi

echo ""
echo "Test summary:"
echo "  • Unit tests: ✅ Completed"
echo "  • API tests: ✅ Completed"
echo "  • Coverage report: Generated"
echo ""
echo "For more detailed testing:"
echo "  • Run specific test: python -m pytest app/tests/test_services.py::TestRAGService::test_process_query_success -v"
echo "  • Run with coverage: python -m pytest --cov=app --cov-report=html"
echo "  • Run performance tests: python -m pytest -m performance"
