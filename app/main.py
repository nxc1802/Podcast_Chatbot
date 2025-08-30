#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main FastAPI Application - Better Version AI RAG Backend
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.api.endpoints import router, init_services
from app.core.config import CORS_ORIGINS, DEBUG
from app import __version__, __description__


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting Better Version AI RAG Backend...")
    print(f"📊 Initializing services...")
    
    # Initialize services (use Pinecone cloud)
    init_services(use_pinecone=True)  # Use Pinecone cloud database
    
    print("✅ Backend ready!")
    yield
    
    # Shutdown
    print("👋 Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Better Version AI - RAG API",
    description=__description__,
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Mount static files (if needed)
try:
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
except RuntimeError:
    pass  # Static directory doesn't exist


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Better Version AI - RAG Backend",
        "version": __version__,
        "description": __description__,
        "api_docs": "/docs",
        "health": "/api/v1/health"
    }


if __name__ == "__main__":
    import uvicorn
    from app.core.config import BACKEND_HOST, BACKEND_PORT
    
    uvicorn.run(
        "app.main:app",
        host=BACKEND_HOST,
        port=BACKEND_PORT,
        reload=DEBUG,
        log_level="info" if DEBUG else "warning"
    )
