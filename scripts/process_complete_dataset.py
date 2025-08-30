#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Process Complete Dataset - Xử lý complete_channel_dataset.json để tạo embeddings
"""

import json
import sys
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
import time

# Add parent directory to path
sys.path.append('..')

from app.core.config import (
    GEMINI_API_KEY, 
    EMBEDDING_MODEL, 
    EMBEDDINGS_FILE,
    BATCH_SIZE
)
from app.services.embedding_service import EmbeddingService
from app.services.pinecone_service import PineconeService


class CompleteDatasetProcessor:
    """Xử lý complete channel dataset để tạo embeddings"""
    
    def __init__(self):
        """Initialize processor"""
        self.embedding_service = EmbeddingService()
        self.pinecone_service = PineconeService()
        self.dataset_path = Path("../scraped_videos/complete_channel_dataset.json")
        self.output_path = Path("../scraped_videos/complete_embedded_dataset.json")
        
        # Load dataset
        self.dataset = self.load_dataset()
        self.total_segments = 0
        
    def load_dataset(self) -> Dict[str, Any]:
        """Load complete channel dataset"""
        try:
            with open(self.dataset_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"✅ Loaded complete dataset:")
            print(f"   📺 Total videos: {data['channel_info']['total_videos']}")
            print(f"   🎯 Success rate: {data['channel_info']['success_rate']}%")
            print(f"   📁 File size: {self.dataset_path.stat().st_size / 1024 / 1024:.1f} MB")
            
            return data
            
        except Exception as e:
            print(f"❌ Error loading dataset: {e}")
            return {}
    
    def extract_segments_from_videos(self) -> List[Dict[str, Any]]:
        """Trích xuất tất cả segments từ videos"""
        all_segments = []
        
        print(f"\n🔄 Extracting segments from {len(self.dataset['videos'])} videos...")
        
        for i, video in enumerate(self.dataset['videos'], 1):
            video_id = video.get('video_id', f'video_{i}')
            video_title = video.get('title', 'Unknown Title')
            
            # Get segments
            segments = video.get('segments', [])
            
            for j, segment in enumerate(segments, 1):
                segment_data = {
                    "id": f"{video_id}_segment_{j}",
                    "text": segment.get('text', ''),
                    "start": segment.get('start', 0),
                    "end": segment.get('end', 0),
                    "duration": segment.get('duration', 0),
                    "word_count": len(segment.get('text', '').split()),
                    "metadata": {
                        "video_id": video_id,
                        "video_title": video_title,
                        "video_url": video.get('url', ''),
                        "channel": "Better Version",
                        "published_date": video.get('published_date', ''),
                        "duration_seconds": video.get('duration_seconds', 0),
                        "view_count": video.get('view_count', 0),
                        "like_count": video.get('like_count', 0),
                        "segment_id": j,
                        "segment_start": segment.get('start', 0),
                        "segment_end": segment.get('end', 0)
                    }
                }
                all_segments.append(segment_data)
            
            # Progress update
            if i % 20 == 0 or i == len(self.dataset['videos']):
                print(f"   Processed {i}/{len(self.dataset['videos'])} videos ({len(all_segments)} segments)")
        
        self.total_segments = len(all_segments)
        print(f"\n✅ Extracted {self.total_segments} segments total")
        
        return all_segments
    
    def create_embeddings_for_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Tạo embeddings cho tất cả segments"""
        embedded_segments = []
        
        print(f"\n🤖 Creating embeddings for {len(segments)} segments...")
        print(f"📦 Batch size: {BATCH_SIZE}")
        
        total_batches = (len(segments) + BATCH_SIZE - 1) // BATCH_SIZE
        
        for i in range(0, len(segments), BATCH_SIZE):
            batch_num = i // BATCH_SIZE + 1
            batch = segments[i:i + BATCH_SIZE]
            
            print(f"\n📦 Processing batch {batch_num}/{total_batches} ({len(batch)} segments)")
            
            for j, segment in enumerate(batch, 1):
                print(f"      Embedding {j}/{len(batch)}: {segment['id']}")
                
                # Create embedding
                embedding = self.embedding_service.create_document_embedding(segment['text'])
                
                if embedding:
                    # Pad to 1024 dimensions for Pinecone
                    padded_embedding = self.embedding_service.pad_embedding(embedding, target_dim=1024)
                    
                    embedded_segment = {
                        "id": segment['id'],
                        "values": padded_embedding,
                        "metadata": segment['metadata']
                    }
                    embedded_segments.append(embedded_segment)
                else:
                    print(f"      ❌ Failed to embed: {segment['id']}")
            
            # Delay between batches to respect API limits
            if batch_num < total_batches:
                print(f"⏱️  Waiting 2s before next batch...")
                time.sleep(2)
        
        print(f"\n✅ Successfully embedded {len(embedded_segments)}/{len(segments)} segments")
        return embedded_segments
    
    def save_embedded_dataset(self, embedded_segments: List[Dict[str, Any]]) -> bool:
        """Lưu embedded dataset"""
        try:
            embedded_dataset = {
                "dataset_info": {
                    "source_dataset": str(self.dataset_path),
                    "embedding_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "embedding_model": EMBEDDING_MODEL,
                    "total_segments": len(embedded_segments),
                    "embedding_dimension": 1024,
                    "api_key_used": GEMINI_API_KEY[:12] + "...",
                    "processing_config": {
                        "batch_size": BATCH_SIZE,
                        "delay_between_batches": 2
                    }
                },
                "pinecone_data": embedded_segments,
                "statistics": {
                    "total_embeddings": len(embedded_segments),
                    "total_words": sum(seg["metadata"].get("word_count", 0) for seg in embedded_segments),
                    "average_words_per_segment": round(sum(seg["metadata"].get("word_count", 0) for seg in embedded_segments) / len(embedded_segments)) if embedded_segments else 0,
                    "unique_videos": len(set(seg["metadata"]["video_id"] for seg in embedded_segments))
                }
            }
            
            with open(self.output_path, 'w', encoding='utf-8') as f:
                json.dump(embedded_dataset, f, ensure_ascii=False, indent=2)
            
            file_size = self.output_path.stat().st_size / 1024 / 1024
            print(f"\n💾 Embedded dataset saved: {self.output_path}")
            print(f"📊 File size: {file_size:.1f} MB")
            
            # Print stats
            stats = embedded_dataset["statistics"]
            print(f"📈 Dataset Statistics:")
            print(f"   🔖 Total embeddings: {stats['total_embeddings']:,}")
            print(f"   📑 Total words: {stats['total_words']:,}")
            print(f"   📺 Unique videos: {stats['unique_videos']}")
            print(f"   📝 Avg words/segment: {stats['average_words_per_segment']}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error saving embedded dataset: {e}")
            return False
    
    def upload_to_pinecone(self, embedded_segments: List[Dict[str, Any]]) -> bool:
        """Upload embeddings to Pinecone"""
        print(f"\n📤 Uploading {len(embedded_segments)} embeddings to Pinecone...")
        
        try:
            # Upload in batches
            upload_result = self.pinecone_service.upload_embeddings(embedded_segments)
            
            if upload_result["success_rate"] > 0.8:
                print(f"✅ Upload successful!")
                print(f"   📊 Uploaded: {upload_result['successful']}/{upload_result['total']}")
                print(f"   📈 Success rate: {upload_result['success_rate']:.1%}")
                
                # Get Pinecone stats
                stats = self.pinecone_service.get_stats()
                if "total_vector_count" in stats:
                    print(f"   🗄️  Pinecone total vectors: {stats['total_vector_count']:,}")
                
                return True
            else:
                print(f"❌ Upload failed - success rate too low: {upload_result['success_rate']:.1%}")
                return False
                
        except Exception as e:
            print(f"❌ Error uploading to Pinecone: {e}")
            return False
    
    def process_complete_workflow(self) -> bool:
        """Xử lý toàn bộ workflow"""
        print("🚀 COMPLETE DATASET PROCESSING WORKFLOW")
        print("=" * 60)
        
        if not self.dataset:
            print("❌ No dataset loaded")
            return False
        
        # Step 1: Extract segments
        segments = self.extract_segments_from_videos()
        if not segments:
            print("❌ No segments extracted")
            return False
        
        # Step 2: Create embeddings
        embedded_segments = self.create_embeddings_for_segments(segments)
        if not embedded_segments:
            print("❌ No embeddings created")
            return False
        
        # Step 3: Save embedded dataset
        if not self.save_embedded_dataset(embedded_segments):
            print("❌ Failed to save embedded dataset")
            return False
        
        # Step 4: Upload to Pinecone
        if not self.upload_to_pinecone(embedded_segments):
            print("❌ Failed to upload to Pinecone")
            return False
        
        print(f"\n🎉 COMPLETE WORKFLOW SUCCESSFUL!")
        print(f"📊 Processed {self.total_segments} segments")
        print(f"🤖 Created {len(embedded_segments)} embeddings")
        print(f"☁️  Stored in Pinecone cloud")
        
        return True


def main():
    """Main function"""
    processor = CompleteDatasetProcessor()
    success = processor.process_complete_workflow()
    
    if success:
        print(f"\n🏆 Ready for RAG system!")
        print(f"📱 Frontend: http://localhost:3000")
        print(f"🔧 Backend: http://localhost:8000")
        print(f"📚 API Docs: http://localhost:8000/docs")
    else:
        print(f"\n❌ Workflow failed - check errors above")


if __name__ == "__main__":
    main()
