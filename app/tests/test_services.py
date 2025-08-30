#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit Tests - Service Tests
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch
from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RAGService


class TestEmbeddingService:
    """Test cases for EmbeddingService"""
    
    def setup_method(self):
        """Setup test method"""
        self.embedding_service = EmbeddingService()
    
    @patch('google.generativeai.embed_content')
    def test_create_embedding_success(self, mock_embed):
        """Test successful embedding creation"""
        # Mock response
        mock_embed.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Test
        result = self.embedding_service.create_embedding("test text")
        
        # Assert
        assert result == [0.1, 0.2, 0.3]
        mock_embed.assert_called_once()
    
    @patch('google.generativeai.embed_content')
    def test_create_embedding_failure(self, mock_embed):
        """Test embedding creation failure"""
        # Mock exception
        mock_embed.side_effect = Exception("API Error")
        
        # Test
        result = self.embedding_service.create_embedding("test text")
        
        # Assert
        assert result is None
    
    def test_pad_embedding(self):
        """Test embedding padding"""
        embedding = [0.1, 0.2, 0.3]
        padded = self.embedding_service.pad_embedding(embedding, target_dim=5)
        
        assert len(padded) == 5
        assert padded == [0.1, 0.2, 0.3, 0.0, 0.0]
    
    def test_pad_embedding_truncate(self):
        """Test embedding truncation when too long"""
        embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        padded = self.embedding_service.pad_embedding(embedding, target_dim=3)
        
        assert len(padded) == 3
        assert padded == [0.1, 0.2, 0.3]
    
    def test_cosine_similarity(self):
        """Test cosine similarity calculation"""
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        c = [1.0, 0.0, 0.0]
        
        # Orthogonal vectors should have similarity 0
        sim_ab = self.embedding_service.cosine_similarity(a, b)
        assert abs(sim_ab) < 1e-10
        
        # Identical vectors should have similarity 1
        sim_ac = self.embedding_service.cosine_similarity(a, c)
        assert abs(sim_ac - 1.0) < 1e-10


class TestRAGService:
    """Test cases for RAGService"""
    
    def setup_method(self):
        """Setup test method"""
        # Create RAG service without Pinecone
        self.rag_service = RAGService(use_pinecone=False)
        
        # Mock in-memory store
        self.mock_embeddings = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
            [0.7, 0.8, 0.9]
        ]
        self.mock_metadata = [
            {"id": "doc1", "text": "Text 1", "video_title": "Video 1", "video_url": "url1"},
            {"id": "doc2", "text": "Text 2", "video_title": "Video 2", "video_url": "url2"},
            {"id": "doc3", "text": "Text 3", "video_title": "Video 3", "video_url": "url3"}
        ]
        
        self.rag_service.set_in_memory_store(self.mock_embeddings, self.mock_metadata)
    
    @patch.object(EmbeddingService, 'create_query_embedding')
    def test_retrieve_documents_success(self, mock_embedding):
        """Test successful document retrieval"""
        # Mock query embedding
        mock_embedding.return_value = [0.1, 0.2, 0.3]
        
        # Test
        results = self.rag_service.retrieve_documents("test query", top_k=2)
        
        # Assert
        assert len(results) == 2
        assert all('id' in result for result in results)
        assert all('score' in result for result in results)
        assert all('metadata' in result for result in results)
    
    @patch.object(EmbeddingService, 'create_query_embedding')
    def test_retrieve_documents_no_embedding(self, mock_embedding):
        """Test document retrieval when embedding fails"""
        # Mock embedding failure
        mock_embedding.return_value = None
        
        # Test
        results = self.rag_service.retrieve_documents("test query")
        
        # Assert
        assert results == []
    
    def test_create_context(self):
        """Test context creation from documents"""
        documents = [
            {
                "metadata": {
                    "text": "This is text 1",
                    "video_title": "Video 1"
                }
            },
            {
                "metadata": {
                    "text": "This is text 2",
                    "video_title": "Video 2"
                }
            }
        ]
        
        context = self.rag_service.create_context(documents)
        
        assert "Video 1" in context
        assert "Video 2" in context
        assert "This is text 1" in context
        assert "This is text 2" in context
    
    def test_create_prompt(self):
        """Test prompt creation"""
        query = "Test query"
        context = "Test context"
        
        prompt = self.rag_service.create_prompt(query, context)
        
        assert query in prompt
        assert context in prompt
        assert "NGUYÊN TẮC TRẢ LỜI" in prompt
    
    @patch.object(RAGService, 'retrieve_documents')
    @patch.object(RAGService, 'generate_answer')
    def test_process_query_success(self, mock_generate, mock_retrieve):
        """Test successful query processing"""
        # Mock retrieval
        mock_retrieve.return_value = [
            {
                "score": 0.9,
                "metadata": {
                    "text": "Test text",
                    "video_title": "Test Video",
                    "video_url": "test_url"
                }
            }
        ]
        
        # Mock generation
        mock_generate.return_value = "Test answer"
        
        # Test
        result = self.rag_service.process_query("test query")
        
        # Assert
        assert result["query"] == "test query"
        assert result["answer"] == "Test answer"
        assert len(result["sources"]) == 1
        assert "processing_time" in result
        assert "timestamp" in result
    
    @patch.object(RAGService, 'retrieve_documents')
    def test_process_query_no_documents(self, mock_retrieve):
        """Test query processing when no documents found"""
        # Mock no documents
        mock_retrieve.return_value = []
        
        # Test
        result = self.rag_service.process_query("test query")
        
        # Assert
        assert result["query"] == "test query"
        assert "không tìm thấy thông tin" in result["answer"].lower()
        assert result["sources"] == []
    
    def test_health_check(self):
        """Test health check"""
        health = self.rag_service.health_check()
        
        assert "embedding_service" in health
        assert "generation_model" in health
        assert "in_memory_vectors" in health
        assert health["in_memory_vectors"] == 3


# Integration tests
class TestIntegration:
    """Integration test cases"""
    
    @pytest.mark.integration
    def test_full_rag_pipeline(self):
        """Test full RAG pipeline with real services"""
        # This would test with real Gemini API calls
        # Skip in unit tests to avoid API costs
        pass


# Test fixtures
@pytest.fixture
def sample_embedding():
    """Sample embedding fixture"""
    return [0.1] * 1024


@pytest.fixture
def sample_documents():
    """Sample documents fixture"""
    return [
        {
            "id": "doc1",
            "score": 0.9,
            "metadata": {
                "text": "Sample text about development",
                "video_title": "Personal Development Video",
                "video_url": "https://youtube.com/watch?v=example1"
            }
        },
        {
            "id": "doc2", 
            "score": 0.8,
            "metadata": {
                "text": "Sample text about mindfulness",
                "video_title": "Mindfulness Video",
                "video_url": "https://youtube.com/watch?v=example2"
            }
        }
    ]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
