#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Complete System - Kiểm tra toàn bộ RAG system
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
BACKEND_URL = "http://localhost:8000/api/v1"
FRONTEND_URL = "http://localhost:3001"

class CompleteSystemTester:
    """Test toàn bộ RAG system"""
    
    def __init__(self):
        """Initialize tester"""
        self.backend_url = BACKEND_URL
        self.frontend_url = FRONTEND_URL
        self.test_results = {}
    
    def test_backend_health(self) -> bool:
        """Test backend health"""
        print("🔍 Testing Backend Health...")
        
        try:
            response = requests.get(f"{self.backend_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Backend Health: {data['api_status']}")
                print(f"📊 Total Embeddings: {data['total_embeddings']}")
                print(f"🤖 Model: {data['embedding_model']}")
                
                self.test_results['backend_health'] = {
                    'status': 'success',
                    'embeddings': data['total_embeddings'],
                    'model': data['embedding_model']
                }
                return True
            else:
                print(f"❌ Backend Health Failed: {response.status_code}")
                self.test_results['backend_health'] = {'status': 'failed', 'code': response.status_code}
                return False
                
        except Exception as e:
            print(f"❌ Backend Health Error: {e}")
            self.test_results['backend_health'] = {'status': 'error', 'message': str(e)}
            return False
    
    def test_rag_query(self, query: str, max_results: int = 3) -> bool:
        """Test RAG query"""
        print(f"\n🔍 Testing RAG Query: '{query}'...")
        
        try:
            payload = {
                "query": query,
                "max_results": max_results
            }
            
            start_time = time.time()
            response = requests.post(
                f"{self.backend_url}/query",
                json=payload,
                timeout=30
            )
            processing_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ RAG Query Successful!")
                print(f"📝 Answer length: {len(data['answer'])} chars")
                print(f"📚 Sources: {len(data['sources'])}")
                print(f"⏱️  Processing time: {data['processing_time']:.2f}s")
                print(f"🎯 Answer preview: {data['answer'][:150]}...")
                
                # Check sources
                for i, source in enumerate(data['sources'][:2], 1):
                    print(f"   {i}. {source['video_title'][:60]}... (Score: {source['similarity_score']:.3f})")
                
                self.test_results['rag_query'] = {
                    'status': 'success',
                    'answer_length': len(data['answer']),
                    'sources_count': len(data['sources']),
                    'processing_time': data['processing_time'],
                    'query': query
                }
                return True
            else:
                print(f"❌ RAG Query Failed: {response.status_code}")
                print(f"Response: {response.text}")
                self.test_results['rag_query'] = {'status': 'failed', 'code': response.status_code}
                return False
                
        except Exception as e:
            print(f"❌ RAG Query Error: {e}")
            self.test_results['rag_query'] = {'status': 'error', 'message': str(e)}
            return False
    
    def test_frontend_connection(self) -> bool:
        """Test frontend connection"""
        print(f"\n🔍 Testing Frontend Connection...")
        
        try:
            response = requests.get(f"{self.frontend_url}", timeout=10)
            if response.status_code == 200:
                content = response.text
                if "Better Version" in content and "AI Podcast Assistant" in content:
                    print("✅ Frontend Connection Successful!")
                    print("📱 Better Version AI Podcast Assistant loaded")
                    
                    self.test_results['frontend_connection'] = {
                        'status': 'success',
                        'title_found': True,
                        'content_length': len(content)
                    }
                    return True
                else:
                    print("❌ Frontend Content Invalid")
                    self.test_results['frontend_connection'] = {'status': 'failed', 'reason': 'invalid_content'}
                    return False
            else:
                print(f"❌ Frontend Connection Failed: {response.status_code}")
                self.test_results['frontend_connection'] = {'status': 'failed', 'code': response.status_code}
                return False
                
        except Exception as e:
            print(f"❌ Frontend Connection Error: {e}")
            self.test_results['frontend_connection'] = {'status': 'error', 'message': str(e)}
            return False
    
    def test_pinecone_integration(self) -> bool:
        """Test Pinecone integration"""
        print(f"\n🔍 Testing Pinecone Integration...")
        
        try:
            # Test with a query that should use Pinecone
            query = "Cách phát triển bản thân hiệu quả?"
            
            payload = {
                "query": query,
                "max_results": 2
            }
            
            response = requests.post(
                f"{self.backend_url}/query",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data['sources'] and len(data['sources']) > 0:
                    print("✅ Pinecone Integration Working!")
                    print(f"📊 Retrieved {len(data['sources'])} sources from cloud database")
                    
                    self.test_results['pinecone_integration'] = {
                        'status': 'success',
                        'sources_retrieved': len(data['sources']),
                        'query': query
                    }
                    return True
                else:
                    print("❌ No sources retrieved from Pinecone")
                    self.test_results['pinecone_integration'] = {'status': 'failed', 'reason': 'no_sources'}
                    return False
            else:
                print(f"❌ Pinecone Test Failed: {response.status_code}")
                self.test_results['pinecone_integration'] = {'status': 'failed', 'code': response.status_code}
                return False
                
        except Exception as e:
            print(f"❌ Pinecone Test Error: {e}")
            self.test_results['pinecone_integration'] = {'status': 'error', 'message': str(e)}
            return False
    
    def run_complete_test(self) -> Dict[str, Any]:
        """Chạy toàn bộ test suite"""
        print("🚀 COMPLETE SYSTEM TEST SUITE")
        print("=" * 60)
        
        # Test 1: Backend Health
        backend_ok = self.test_backend_health()
        
        # Test 2: RAG Query
        rag_ok = False
        if backend_ok:
            rag_ok = self.test_rag_query("Cách phát triển bản thân hiệu quả?", 3)
        
        # Test 3: Frontend Connection
        frontend_ok = self.test_frontend_connection()
        
        # Test 4: Pinecone Integration
        pinecone_ok = False
        if backend_ok:
            pinecone_ok = self.test_pinecone_integration()
        
        # Summary
        print(f"\n📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = 4
        passed_tests = sum([
            1 if backend_ok else 0,
            1 if rag_ok else 0,
            1 if frontend_ok else 0,
            1 if pinecone_ok else 0
        ])
        
        print(f"✅ Passed: {passed_tests}/{total_tests}")
        print(f"❌ Failed: {total_tests - passed_tests}/{total_tests}")
        
        if passed_tests == total_tests:
            print(f"\n🎉 ALL TESTS PASSED! SYSTEM IS READY!")
        else:
            print(f"\n⚠️  SOME TESTS FAILED. CHECK RESULTS ABOVE.")
        
        # Save results
        self.test_results['summary'] = {
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'success_rate': f"{passed_tests/total_tests*100:.1f}%"
        }
        
        return self.test_results


def main():
    """Main function"""
    tester = CompleteSystemTester()
    results = tester.run_complete_test()
    
    # Save results to file
    with open('system_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Test results saved to: system_test_results.json")
    
    if results['summary']['passed_tests'] == results['summary']['total_tests']:
        print(f"\n🏆 SYSTEM STATUS: PRODUCTION READY!")
        print(f"📱 Frontend: {FRONTEND_URL}")
        print(f"🔧 Backend: {BACKEND_URL}")
        print(f"📚 API Docs: {BACKEND_URL.replace('/api/v1', '')}/docs")
    else:
        print(f"\n⚠️  SYSTEM STATUS: NEEDS ATTENTION")


if __name__ == "__main__":
    main()
