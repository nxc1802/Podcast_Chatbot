#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG Service - Retrieval Augmented Generation
"""

from typing import Dict, List, Any, Optional
import google.generativeai as genai
from datetime import datetime

from app.core.config import (
    GEMINI_API_KEY, 
    GENERATION_MODEL, 
    TOP_K_RESULTS, 
    MAX_CONTEXT_LENGTH
)
from app.services.embedding_service import EmbeddingService
from app.services.pinecone_service import PineconeService


class RAGService:
    """Professional RAG service for question answering"""
    
    def __init__(self, use_pinecone: bool = True):
        """
        Initialize RAG service
        
        Args:
            use_pinecone: Whether to use Pinecone or in-memory search
        """
        self.embedding_service = EmbeddingService()
        self.pinecone_service = PineconeService() if use_pinecone else None
        self.use_pinecone = use_pinecone
        self.in_memory_store = None
        
        # Configure Gemini for generation
        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(GENERATION_MODEL)
    
    def set_in_memory_store(self, embeddings: List[List[float]], metadata: List[Dict]):
        """Set in-memory vector store for fallback"""
        self.in_memory_store = {
            "embeddings": embeddings,
            "metadata": metadata
        }
    
    def retrieve_documents(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for query
        
        Args:
            query: Search query
            top_k: Number of documents to retrieve
            
        Returns:
            List of relevant documents with scores
        """
        if top_k is None:
            top_k = TOP_K_RESULTS
        
        # Create query embedding
        query_embedding = self.embedding_service.create_query_embedding(query)
        if not query_embedding:
            return []
        
        # Pad embedding to correct dimension
        query_embedding = self.embedding_service.pad_embedding(query_embedding)
        
        # Retrieve from Pinecone or in-memory
        if self.use_pinecone and self.pinecone_service:
            try:
                results = self.pinecone_service.query_vectors(
                    query_embedding=query_embedding,
                    top_k=top_k,
                    include_metadata=True
                )
                return results
            except Exception as e:
                print(f"Pinecone retrieval failed: {e}")
                # Fallback to in-memory if available
                if self.in_memory_store:
                    return self._search_in_memory(query_embedding, top_k)
                return []
        else:
            # Use in-memory search
            if self.in_memory_store:
                return self._search_in_memory(query_embedding, top_k)
            return []
    
    def _search_in_memory(self, query_embedding: List[float], top_k: int) -> List[Dict[str, Any]]:
        """Search in-memory vector store"""
        import numpy as np
        
        embeddings = self.in_memory_store["embeddings"]
        metadata = self.in_memory_store["metadata"]
        
        # Calculate similarities
        similarities = []
        query_np = np.array(query_embedding)
        
        for i, emb in enumerate(embeddings):
            emb_np = np.array(emb)
            sim = np.dot(query_np, emb_np) / (np.linalg.norm(query_np) * np.linalg.norm(emb_np))
            similarities.append((sim, i))
        
        # Sort and get top-k
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        results = []
        for sim, idx in similarities[:top_k]:
            result = {
                "id": metadata[idx].get("id", f"doc_{idx}"),
                "score": float(sim),
                "metadata": metadata[idx]
            }
            results.append(result)
        
        return results
    
    def create_context(self, documents: List[Dict[str, Any]]) -> str:
        """Create context from retrieved documents"""
        context_parts = []
        current_length = 0
        
        for doc in documents:
            metadata = doc.get('metadata', {})
            text = metadata.get('text', '')
            video_title = metadata.get('video_title', 'Unknown')
            video_url = metadata.get('video_url', '')
            video_id = metadata.get('video_id', '')
            
            # Format context with video info
            formatted_text = f"[VIDEO: {video_title}]\n"
            if video_url:
                formatted_text += f"[LINK: {video_url}]\n"
            elif video_id:
                formatted_text += f"[LINK: https://www.youtube.com/watch?v={video_id}]\n"
            formatted_text += f"[NỘI DUNG: {text}]\n"
            
            # Check length limit
            if current_length + len(formatted_text) > MAX_CONTEXT_LENGTH:
                break
            
            context_parts.append(formatted_text)
            current_length += len(formatted_text)
        
        return "\n---\n".join(context_parts)
    
    def create_prompt(self, query: str, context: str) -> str:
        """Create RAG prompt for generation"""
        prompt = f"""# BỐI CẢNH
Bạn là một AI tư vấn chuyên nghiệp về Podcast và phát triển bản thân, được đào tạo dựa trên nội dung từ kênh YouTube "Better Version" - một kênh chuyên về tâm linh, phát triển bản thân và triết học cuộc sống.

# KIẾN THỨC ĐƯỢC CUNG CẤP
Dưới đây là nội dung từ các video liên quan:
{context}

# YÊU CẦU TRẢ LỜI
1. **CHỈ SỬ DỤNG** kiến thức từ phần "KIẾN THỨC ĐƯỢC CUNG CẤP" ở trên
2. **TRẢ LỜI CỞI MỞ, THÂN THIỆN** bằng tiếng Việt tự nhiên
3. **TRÍCH DẪN TÊN VIDEO** cụ thể khi đưa ra thông tin
4. **THEO FORMAT GỢI Ý VIDEO** để user có thể tìm hiểu thêm
5. **GỬI LINK YOUTUBE** của các video được tham khảo

# CÂU HỎI CỦA USER
{query}

# HƯỚNG DẪN TRẢ LỜI
- Bắt đầu bằng lời chào thân thiện
- Trả lời câu hỏi một cách rõ ràng, có cấu trúc
- Sử dụng bullet points hoặc số thứ tự để dễ đọc
- Kết thúc bằng gợi ý video liên quan và link YouTube
- Nếu không có thông tin trong context, hãy nói rõ và gợi ý video khác

Hãy trả lời theo yêu cầu trên:"""
        
        return prompt
    
    def generate_answer(self, prompt: str) -> str:
        """Generate answer using Gemini"""
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.8,
                    "top_k": 40,
                    "max_output_tokens": 1000,
                }
            )
            
            return response.text
            
        except Exception as e:
            print(f"Error generating answer: {e}")
            return "Xin lỗi, đã có lỗi xảy ra khi tạo câu trả lời. Vui lòng thử lại."
    
    def process_query(self, 
                     query: str, 
                     max_results: int = 3, 
                     include_sources: bool = True) -> Dict[str, Any]:
        """
        Process complete RAG query
        
        Args:
            query: User query
            max_results: Max number of source documents to return
            include_sources: Whether to include source information
            
        Returns:
            Complete response with answer and sources
        """
        start_time = datetime.now()
        
        # Step 1: Retrieve relevant documents
        relevant_docs = self.retrieve_documents(query, TOP_K_RESULTS)
        
        if not relevant_docs:
            return {
                "query": query,
                "answer": "Tôi không tìm thấy thông tin liên quan trong cơ sở dữ liệu.",
                "sources": [],
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
        
        # Step 2: Create context
        context = self.create_context(relevant_docs)
        
        # Step 3: Generate answer
        prompt = self.create_prompt(query, context)
        answer = self.generate_answer(prompt)
        
        # Step 4: Prepare sources
        sources = []
        if include_sources:
            for doc in relevant_docs[:max_results]:
                metadata = doc.get('metadata', {})
                sources.append({
                    "video_title": metadata.get('video_title', 'Unknown'),
                    "video_url": metadata.get('video_url', ''),
                    "similarity_score": doc.get('score', 0),
                    "text_preview": metadata.get('text', '')[:200] + "..." if len(metadata.get('text', '')) > 200 else metadata.get('text', '')
                })
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "processing_time": processing_time,
            "timestamp": datetime.now().isoformat()
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for RAG service"""
        health = {
            "embedding_service": "healthy",
            "generation_model": GENERATION_MODEL,
            "pinecone_service": "disabled"
        }
        
        if self.use_pinecone and self.pinecone_service:
            pinecone_health = self.pinecone_service.health_check()
            health["pinecone_service"] = pinecone_health["status"]
            health["total_vectors"] = pinecone_health.get("total_vectors", 0)
        
        if self.in_memory_store:
            health["in_memory_vectors"] = len(self.in_memory_store["embeddings"])
        
        return health
