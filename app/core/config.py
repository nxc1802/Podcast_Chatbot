#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration - Environment Variables and Settings
"""

import os
from pathlib import Path

# Load environment variables from .env file if exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass  # dotenv not installed

# Gemini AI Configuration
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'AIzaSyBIOCwsdNeI3YYibk2oQg06Ax9FeM2HvaA')
EMBEDDING_MODEL = "models/text-embedding-004"
GENERATION_MODEL = "models/gemini-2.0-flash-exp"

# Pinecone Configuration
PINECONE_API_KEY = os.getenv('PINECONE_API_KEY', 'pcsk_42RWNr_BH9zjs4pEtow5jTq6dSD84ELcqtg3j9w38n9CSZnaKDV1Fz4iN4zaiU453feer2')
PINECONE_HOST = os.getenv('PINECONE_HOST', 'https://podcast-j8zdde2.svc.aped-4627-b74a.pinecone.io')
PINECONE_INDEX_NAME = os.getenv('PINECONE_INDEX_NAME', 'podcast-j8zdde2')
PINECONE_DIMENSION = int(os.getenv('PINECONE_DIMENSION', '1024'))

# Server Configuration
BACKEND_HOST = os.getenv('BACKEND_HOST', '0.0.0.0')
BACKEND_PORT = int(os.getenv('BACKEND_PORT', '8000'))
FRONTEND_HOST = os.getenv('FRONTEND_HOST', '0.0.0.0')
FRONTEND_PORT = int(os.getenv('FRONTEND_PORT', '3000'))

# RAG Configuration
TOP_K_RESULTS = int(os.getenv('TOP_K_RESULTS', '5'))
MAX_CONTEXT_LENGTH = int(os.getenv('MAX_CONTEXT_LENGTH', '8000'))
BATCH_SIZE = int(os.getenv('BATCH_SIZE', '50'))

# Security
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
DEBUG = os.getenv('DEBUG', 'true').lower() == 'true'

# Data Paths
DATA_DIR = Path("scraped_videos")  # Current location
EMBEDDINGS_FILE = DATA_DIR / "complete_embedded_dataset.json"  # Use complete dataset
SEAMLESS_FILE = DATA_DIR / "complete_channel_dataset.json"

# YouTube Scraper Configuration
YOUTUBE_CHANNEL = "https://www.youtube.com/@betterversionvn"
SEGMENT_DURATION_MINUTES = 3
MAX_VIDEOS = None  # None for all videos

# Create directories
DATA_DIR.mkdir(exist_ok=True)
