#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Endpoints - FastAPI routes
"""

import json
from typing import Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

from app.models.schemas import (
    QueryRequest, QueryResponse, 
    SearchRequest, SearchResponse,
    HealthResponse, ErrorResponse,
    UploadRequest, UploadResponse
)
from app.services.rag_service import RAGService
from app.services.pinecone_service import PineconeService
from app.core.config import EMBEDDINGS_FILE, EMBEDDING_MODEL, GENERATION_MODEL

# Create router
router = APIRouter()

# Global services (will be initialized in main app)
rag_service = None
vector_store_loaded = False


def get_rag_service() -> RAGService:
    """Dependency to get RAG service"""
    global rag_service
    if rag_service is None:
        raise HTTPException(status_code=503, detail="RAG service not initialized")
    return rag_service


def init_services(use_pinecone: bool = True):
    """Initialize services"""
    global rag_service, vector_store_loaded
    
    try:
        # Initialize RAG service
        rag_service = RAGService(use_pinecone=use_pinecone)
        
        # Load embeddings for in-memory fallback
        if not use_pinecone:
            load_in_memory_embeddings()
        
        vector_store_loaded = True
        print("✅ Services initialized successfully")
        
    except Exception as e:
        print(f"❌ Error initializing services: {e}")
        vector_store_loaded = False


def load_in_memory_embeddings():
    """Load embeddings into memory"""
    global rag_service
    
    try:
        with open(str(EMBEDDINGS_FILE), 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        embeddings = []
        metadata = []
        
        for item in data['pinecone_data']:
            embeddings.append(item['values'])
            metadata.append({
                "id": item['id'],
                "text": item['metadata'].get('text', ''),
                "video_title": item['metadata'].get('video_title', 'Unknown'),
                "video_id": item['metadata'].get('video_id', ''),
                "video_url": item['metadata'].get('video_url', ''),
                "word_count": item['metadata'].get('word_count', 0),
                "channel": item['metadata'].get('channel', 'Better Version'),
                "published_date": item['metadata'].get('published_date', ''),
                "segment_id": item['metadata'].get('segment_id', 0),
                "segment_start": item['metadata'].get('segment_start', 0),
                "segment_end": item['metadata'].get('segment_end', 0)
            })
        
        rag_service.set_in_memory_store(embeddings, metadata)
        print(f"✅ Loaded {len(embeddings)} embeddings into memory from complete dataset")
        
    except Exception as e:
        print(f"❌ Error loading embeddings: {e}")
        import traceback
        traceback.print_exc()


@router.get("/", response_model=Dict[str, Any])
async def root():
    """Root endpoint"""
    return {
        "message": "Better Version AI - RAG API",
        "version": "1.0.0",
        "status": "running",
        "embeddings_loaded": vector_store_loaded,
        "docs": "/docs"
    }


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    global vector_store_loaded
    
    # Check RAG service health if available
    total_embeddings = 0
    if rag_service:
        health_info = rag_service.health_check()
        total_embeddings = health_info.get("total_vectors", 0) or health_info.get("in_memory_vectors", 0)
    
    return HealthResponse(
        api_status="healthy" if vector_store_loaded else "degraded",
        embeddings_loaded=vector_store_loaded,
        total_embeddings=total_embeddings,
        embedding_model=EMBEDDING_MODEL,
        generation_model=GENERATION_MODEL,
        timestamp=datetime.now().isoformat()
    )


@router.post("/query", response_model=QueryResponse)
async def query_rag(
    request: QueryRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """RAG query endpoint"""
    try:
        if not vector_store_loaded:
            raise HTTPException(
                status_code=503, 
                detail="Vector store not loaded. Please check server initialization."
            )
        
        result = rag_service.process_query(
            query=request.query,
            max_results=request.max_results,
            include_sources=request.include_sources
        )
        
        return QueryResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/search", response_model=SearchResponse)
async def search_similar(
    request: SearchRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """Direct similarity search endpoint"""
    try:
        if not vector_store_loaded:
            raise HTTPException(status_code=503, detail="Vector store not loaded")
        
        # Retrieve documents
        results = rag_service.retrieve_documents(request.query, request.top_k)
        
        return SearchResponse(
            query=request.query,
            results=results,
            total_found=len(results)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@router.post("/upload", response_model=UploadResponse)
async def upload_embeddings(request: UploadRequest):
    """Upload embeddings to vector store"""
    global vector_store_loaded
    
    try:
        start_time = datetime.now()
        
        # For now, just reload in-memory embeddings
        if rag_service and hasattr(rag_service, 'pinecone_service') and rag_service.pinecone_service:
            # Use Pinecone
            with open(str(EMBEDDINGS_FILE), 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            embeddings_data = data['pinecone_data']
            upload_result = rag_service.pinecone_service.upload_embeddings(embeddings_data)
            
            vector_store_loaded = True
            upload_time = (datetime.now() - start_time).total_seconds()
            
            return UploadResponse(
                success=upload_result["success_rate"] > 0.8,
                total_uploaded=upload_result["successful"],
                message=f"Uploaded {upload_result['successful']}/{upload_result['total']} vectors",
                upload_time=upload_time
            )
        else:
            # Reload in-memory
            load_in_memory_embeddings()
            vector_store_loaded = True
            upload_time = (datetime.now() - start_time).total_seconds()
            
            return UploadResponse(
                success=True,
                total_uploaded=len(rag_service.in_memory_store["embeddings"]) if rag_service.in_memory_store else 0,
                message="Reloaded in-memory embeddings",
                upload_time=upload_time
            )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload error: {str(e)}")


@router.get("/stats")
async def get_stats():
    """Get vector store statistics"""
    try:
        if not rag_service:
            raise HTTPException(status_code=503, detail="RAG service not available")
        
        stats = rag_service.health_check()
        
        return {
            "vector_store_stats": stats,
            "api_stats": {
                "embeddings_loaded": vector_store_loaded,
                "timestamp": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stats error: {str(e)}")


# Error handlers will be added to main app, not router
