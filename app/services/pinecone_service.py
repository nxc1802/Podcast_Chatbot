#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pinecone Service - Professional Pinecone integration
"""

import json
import time
from typing import Dict, List, Any, Optional
from pinecone import Pinecone
import numpy as np
from datetime import datetime

from app.core.config import (
    PINECONE_API_KEY, 
    PINECONE_HOST, 
    PINECONE_INDEX_NAME, 
    PINECONE_DIMENSION,
    BATCH_SIZE,
    EMBEDDINGS_FILE
)


class PineconeService:
    """Professional Pinecone service for vector operations"""
    
    def __init__(self):
        """Initialize Pinecone service"""
        self.pc = None
        self.index = None
        self._connect()
    
    def _connect(self):
        """Connect to Pinecone"""
        try:
            self.pc = Pinecone(api_key=PINECONE_API_KEY)
            self.index = self.pc.Index(host=PINECONE_HOST)
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Pinecone: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for Pinecone connection"""
        try:
            stats = self.index.describe_index_stats()
            return {
                "status": "healthy",
                "total_vectors": stats.get('total_vector_count', 0),
                "dimension": stats.get('dimension', 0),
                "index_fullness": stats.get('index_fullness', 0)
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    def upsert_vectors(self, vectors: List[Dict]) -> bool:
        """Upsert vectors to Pinecone"""
        try:
            self.index.upsert(vectors=vectors)
            return True
        except Exception as e:
            print(f"Error upserting vectors: {e}")
            return False
    
    def upload_embeddings(self, embeddings_data: List[Dict]) -> Dict[str, Any]:
        """Upload embeddings in batches"""
        total = len(embeddings_data)
        success_count = 0
        
        for i in range(0, total, BATCH_SIZE):
            batch = embeddings_data[i:i + BATCH_SIZE]
            if self.upsert_vectors(batch):
                success_count += len(batch)
            time.sleep(0.5)  # Rate limiting
        
        return {
            "total": total,
            "successful": success_count,
            "success_rate": success_count / total if total > 0 else 0
        }
    
    def query_vectors(self, 
                     query_embedding: List[float], 
                     top_k: int = 5,
                     include_metadata: bool = True) -> List[Dict]:
        """Query vectors from Pinecone"""
        try:
            # Ensure correct dimension
            if len(query_embedding) != PINECONE_DIMENSION:
                if len(query_embedding) < PINECONE_DIMENSION:
                    query_embedding = query_embedding + [0.0] * (PINECONE_DIMENSION - len(query_embedding))
                else:
                    query_embedding = query_embedding[:PINECONE_DIMENSION]
            
            response = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=include_metadata
            )
            
            results = []
            for match in response['matches']:
                result = {
                    "id": match['id'],
                    "score": match['score'],
                    "metadata": match.get('metadata', {}) if include_metadata else {}
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            print(f"Error querying vectors: {e}")
            return []
    
    def delete_vectors(self, ids: List[str]) -> bool:
        """Delete vectors by IDs"""
        try:
            self.index.delete(ids=ids)
            return True
        except Exception as e:
            print(f"Error deleting vectors: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get detailed index statistics"""
        try:
            return self.index.describe_index_stats()
        except Exception as e:
            return {"error": str(e)}
