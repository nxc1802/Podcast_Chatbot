#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Embedding Service - Gemini AI embeddings
"""

from typing import List, Optional
import google.generativeai as genai
import numpy as np

from app.core.config import GEMINI_API_KEY, EMBEDDING_MODEL


class EmbeddingService:
    """Professional embedding service using Gemini AI"""
    
    def __init__(self):
        """Initialize embedding service"""
        genai.configure(api_key=GEMINI_API_KEY)
    
    def create_embedding(self, text: str, task_type: str = "retrieval_document") -> Optional[List[float]]:
        """
        Create embedding for text
        
        Args:
            text: Text to embed
            task_type: Type of task (retrieval_document, retrieval_query, etc.)
            
        Returns:
            Embedding vector or None if failed
        """
        try:
            # Truncate text if too long
            if len(text) > 30000:
                text = text[:30000] + "..."
            
            result = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=text,
                task_type=task_type
            )
            
            return result['embedding']
            
        except Exception as e:
            print(f"Error creating embedding: {e}")
            return None
    
    def create_query_embedding(self, query: str) -> Optional[List[float]]:
        """Create embedding for search query"""
        return self.create_embedding(query, task_type="retrieval_query")
    
    def create_document_embedding(self, document: str) -> Optional[List[float]]:
        """Create embedding for document"""
        return self.create_embedding(document, task_type="retrieval_document")
    
    def pad_embedding(self, embedding: List[float], target_dim: int = 1024) -> List[float]:
        """Pad embedding to target dimension"""
        if len(embedding) >= target_dim:
            return embedding[:target_dim]
        
        return embedding + [0.0] * (target_dim - len(embedding))
    
    def cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        a_np = np.array(a)
        b_np = np.array(b)
        
        return np.dot(a_np, b_np) / (np.linalg.norm(a_np) * np.linalg.norm(b_np))
    
    def batch_embed_texts(self, texts: List[str], task_type: str = "retrieval_document") -> List[Optional[List[float]]]:
        """Create embeddings for multiple texts"""
        embeddings = []
        
        for text in texts:
            embedding = self.create_embedding(text, task_type)
            embeddings.append(embedding)
        
        return embeddings
