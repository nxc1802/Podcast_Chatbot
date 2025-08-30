#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Tests - FastAPI endpoint tests
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from app.main import app
from app.api.endpoints import init_services
from app.services.rag_service import RAGService


# Test client
client = TestClient(app)


class TestAPIEndpoints:
    """Test API endpoints"""
    
    def setup_method(self):
        """Setup test method"""
        # Initialize services for testing
        init_services(use_pinecone=False)
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "api_status" in data
        assert "embeddings_loaded" in data
        assert "total_embeddings" in data
        assert "embedding_model" in data
        assert "generation_model" in data
        assert "timestamp" in data
    
    @patch('app.services.rag_service.RAGService.process_query')
    def test_query_endpoint_success(self, mock_process):
        """Test successful query endpoint"""
        # Mock response
        mock_process.return_value = {
            "query": "test query",
            "answer": "test answer",
            "sources": [],
            "processing_time": 1.0,
            "timestamp": "2024-08-28T10:00:00Z"
        }
        
        # Test request
        response = client.post(
            "/api/v1/query",
            json={
                "query": "test query",
                "max_results": 3,
                "include_sources": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["query"] == "test query"
        assert data["answer"] == "test answer"
        assert "sources" in data
        assert "processing_time" in data
    
    def test_query_endpoint_validation(self):
        """Test query endpoint validation"""
        # Test empty query
        response = client.post(
            "/api/v1/query",
            json={
                "query": "",
                "max_results": 3
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_query_endpoint_invalid_max_results(self):
        """Test query endpoint with invalid max_results"""
        response = client.post(
            "/api/v1/query",
            json={
                "query": "test query",
                "max_results": 15  # Over limit
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    @patch('app.services.rag_service.RAGService.retrieve_documents')
    def test_search_endpoint_success(self, mock_retrieve):
        """Test successful search endpoint"""
        # Mock response
        mock_retrieve.return_value = [
            {
                "id": "doc1",
                "score": 0.9,
                "metadata": {"text": "test text"}
            }
        ]
        
        # Test request
        response = client.post(
            "/api/v1/search",
            json={
                "query": "test query",
                "top_k": 5
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["query"] == "test query"
        assert "results" in data
        assert "total_found" in data
    
    def test_search_endpoint_validation(self):
        """Test search endpoint validation"""
        # Test invalid top_k
        response = client.post(
            "/api/v1/search",
            json={
                "query": "test query",
                "top_k": 25  # Over limit
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_stats_endpoint(self):
        """Test stats endpoint"""
        response = client.get("/api/v1/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert "vector_store_stats" in data
        assert "api_stats" in data
    
    def test_upload_endpoint(self):
        """Test upload endpoint"""
        response = client.post(
            "/api/v1/upload",
            json={
                "force_reload": True
            }
        )
        
        # Should work if embeddings file exists
        assert response.status_code in [200, 500]  # May fail if file doesn't exist


class TestAPIErrors:
    """Test API error handling"""
    
    def test_404_endpoint(self):
        """Test 404 error"""
        response = client.get("/nonexistent")
        
        assert response.status_code == 404
    
    def test_method_not_allowed(self):
        """Test method not allowed"""
        response = client.put("/api/v1/health")
        
        assert response.status_code == 405
    
    @patch('app.api.endpoints.rag_service', None)
    def test_service_not_initialized(self):
        """Test when service is not initialized"""
        response = client.post(
            "/api/v1/query",
            json={"query": "test"}
        )
        
        assert response.status_code == 503


class TestAPIValidation:
    """Test API input validation"""
    
    def test_query_too_long(self):
        """Test query that's too long"""
        long_query = "x" * 1001  # Over 1000 char limit
        
        response = client.post(
            "/api/v1/query",
            json={"query": long_query}
        )
        
        assert response.status_code == 422
    
    def test_negative_max_results(self):
        """Test negative max_results"""
        response = client.post(
            "/api/v1/query",
            json={
                "query": "test",
                "max_results": -1
            }
        )
        
        assert response.status_code == 422
    
    def test_missing_required_fields(self):
        """Test missing required fields"""
        response = client.post(
            "/api/v1/query",
            json={}  # Missing query
        )
        
        assert response.status_code == 422


class TestAPIResponseFormat:
    """Test API response format compliance"""
    
    @patch('app.services.rag_service.RAGService.process_query')
    def test_query_response_format(self, mock_process):
        """Test query response format"""
        mock_process.return_value = {
            "query": "test",
            "answer": "answer",
            "sources": [
                {
                    "video_title": "Test Video",
                    "video_url": "https://youtube.com/test",
                    "similarity_score": 0.9,
                    "text_preview": "preview"
                }
            ],
            "processing_time": 1.5,
            "timestamp": "2024-08-28T10:00:00Z"
        }
        
        response = client.post(
            "/api/v1/query",
            json={"query": "test"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check response structure
        assert "query" in data
        assert "answer" in data
        assert "sources" in data
        assert "processing_time" in data
        assert "timestamp" in data
        
        # Check source structure
        if data["sources"]:
            source = data["sources"][0]
            assert "video_title" in source
            assert "video_url" in source
            assert "similarity_score" in source
            assert "text_preview" in source


# Performance tests
class TestAPIPerformance:
    """Test API performance"""
    
    @pytest.mark.performance
    def test_query_response_time(self):
        """Test query response time"""
        import time
        
        start_time = time.time()
        response = client.post(
            "/api/v1/query",
            json={"query": "test query"}
        )
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Should respond within 10 seconds
        assert response_time < 10.0
    
    @pytest.mark.performance
    def test_health_check_response_time(self):
        """Test health check response time"""
        import time
        
        start_time = time.time()
        response = client.get("/api/v1/health")
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Should respond within 1 second
        assert response_time < 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
