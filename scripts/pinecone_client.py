#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pinecone Client - Fixed Pinecone integration với API key
"""

import json
import time
from typing import Dict, List, Any, Optional
from pinecone import Pinecone
import numpy as np
from datetime import datetime

import sys
sys.path.append('..')
from app.core.config import (
    PINECONE_API_KEY, 
    PINECONE_HOST, 
    PINECONE_INDEX_NAME, 
    PINECONE_DIMENSION,
    BATCH_SIZE,
    EMBEDDINGS_FILE
)


class PineconeClient:
    """Fixed Pinecone client với proper API key authentication"""
    
    def __init__(self):
        """Initialize Pinecone client"""
        self.pc = None
        self.index = None
        self.embedded_data = None
        
        # Initialize connection
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize Pinecone connection với API key"""
        try:
            print(f"🔗 Connecting to Pinecone...")
            print(f"   API Key: {PINECONE_API_KEY[:12]}...")
            print(f"   Host: {PINECONE_HOST}")
            print(f"   Index: {PINECONE_INDEX_NAME}")
            
            # Create Pinecone instance với API key
            self.pc = Pinecone(api_key=PINECONE_API_KEY)
            
            # Connect to index
            self.index = self.pc.Index(host=PINECONE_HOST)
            
            print(f"✅ Pinecone connection successful!")
            
        except Exception as e:
            print(f"❌ Pinecone connection failed: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test Pinecone connection"""
        if not self.index:
            print("❌ No index connection")
            return False
        
        try:
            stats = self.index.describe_index_stats()
            print(f"✅ Pinecone connection test successful!")
            print(f"📊 Index stats:")
            print(f"   Total vectors: {stats.get('total_vector_count', 0)}")
            print(f"   Dimension: {stats.get('dimension', 0)}")
            print(f"   Index fullness: {stats.get('index_fullness', 0):.2%}")
            return True
            
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False
    
    def load_embeddings(self, file_path: str = None) -> bool:
        """Load embeddings from file"""
        if file_path is None:
            file_path = "../scraped_videos/embedded_dataset.json"
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.embedded_data = data
            embeddings_count = len(data.get('pinecone_data', []))
            print(f"✅ Loaded {embeddings_count} embeddings from {file_path}")
            return True
            
        except Exception as e:
            print(f"❌ Error loading embeddings: {e}")
            return False
    
    def upload_batch(self, vectors: List[Dict]) -> bool:
        """Upload một batch vectors to Pinecone"""
        if not self.index:
            return False
        
        try:
            self.index.upsert(vectors=vectors)
            return True
        except Exception as e:
            print(f"      ❌ Upload batch failed: {e}")
            return False
    
    def upload_all_embeddings(self) -> bool:
        """Upload tất cả embeddings to Pinecone"""
        if not self.embedded_data:
            print("❌ No embeddings data. Load first.")
            return False
        
        embeddings = self.embedded_data['pinecone_data']
        total = len(embeddings)
        
        print(f"\n📤 Uploading {total} embeddings to Pinecone...")
        print(f"📦 Batch size: {BATCH_SIZE}")
        
        success_count = 0
        total_batches = (total + BATCH_SIZE - 1) // BATCH_SIZE
        
        for i in range(0, total, BATCH_SIZE):
            batch_num = i // BATCH_SIZE + 1
            batch = embeddings[i:i + BATCH_SIZE]
            
            print(f"   📦 Batch {batch_num}/{total_batches} ({len(batch)} vectors)... ", end='')
            
            if self.upload_batch(batch):
                success_count += len(batch)
                print("✅")
            else:
                print("❌")
            
            # Delay between batches
            time.sleep(0.5)
        
        print(f"\n✅ Upload complete: {success_count}/{total} vectors uploaded")
        
        # Wait for indexing
        if success_count > 0:
            print("⏱️  Waiting for indexing...")
            time.sleep(5)
        
        return success_count == total
    
    def query(self, query_embedding: List[float], top_k: int = 5) -> List[Dict]:
        """Query Pinecone index"""
        if not self.index:
            print("❌ No index connection for query")
            return []
        
        try:
            # Ensure embedding is correct dimension
            if len(query_embedding) != PINECONE_DIMENSION:
                if len(query_embedding) < PINECONE_DIMENSION:
                    query_embedding = query_embedding + [0.0] * (PINECONE_DIMENSION - len(query_embedding))
                else:
                    query_embedding = query_embedding[:PINECONE_DIMENSION]
            
            response = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True
            )
            
            results = []
            for match in response['matches']:
                result = {
                    "id": match['id'],
                    "score": match['score'],
                    "metadata": match.get('metadata', {})
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            print(f"❌ Query failed: {e}")
            return []
    
    def test_query(self, query_text: str = "phát triển bản thân", top_k: int = 3):
        """Test query với sample text"""
        try:
            # Create query embedding using Gemini
            import google.generativeai as genai
            from config import GEMINI_API_KEY, EMBEDDING_MODEL
            
            genai.configure(api_key=GEMINI_API_KEY)
            
            result = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=query_text,
                task_type="retrieval_query"
            )
            
            query_embedding = result['embedding']
            
            # Query Pinecone
            results = self.query(query_embedding, top_k)
            
            print(f"\n🔍 Test Query: '{query_text}'")
            print("-" * 50)
            
            for i, result in enumerate(results, 1):
                print(f"\n{i}. Score: {result['score']:.4f}")
                print(f"   Video: {result['metadata'].get('video_title', 'Unknown')[:60]}...")
                print(f"   Text: {result['metadata'].get('text', '')[:120]}...")
            
            return results
            
        except Exception as e:
            print(f"❌ Test query failed: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get Pinecone index statistics"""
        if not self.index:
            return {}
        
        try:
            stats = self.index.describe_index_stats()
            
            print(f"\n📊 PINECONE INDEX STATISTICS")
            print("-" * 40)
            print(f"Total vectors: {stats.get('total_vector_count', 0):,}")
            print(f"Index fullness: {stats.get('index_fullness', 0):.2%}")
            print(f"Dimension: {stats.get('dimension', 0)}")
            
            if 'namespaces' in stats:
                for namespace, ns_stats in stats['namespaces'].items():
                    print(f"Namespace '{namespace}': {ns_stats.get('vector_count', 0)} vectors")
            
            return stats
            
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}


def main():
    """Test Pinecone client"""
    print("🚀 PINECONE CLIENT - Fixed with API Key")
    print("=" * 50)
    
    try:
        # Initialize client
        client = PineconeClient()
        
        # Test connection
        if not client.test_connection():
            print("❌ Connection test failed")
            return
        
        # Load and upload embeddings
        if client.load_embeddings():
            if client.upload_all_embeddings():
                # Get stats
                client.get_stats()
                
                # Test query
                client.test_query("tâm linh và phát triển bản thân")
                
                print(f"\n🎯 Pinecone client working perfectly!")
            else:
                print(f"❌ Upload failed")
        else:
            print(f"❌ Failed to load embeddings")
            
    except Exception as e:
        print(f"❌ Pinecone client error: {e}")


if __name__ == "__main__":
    main()
