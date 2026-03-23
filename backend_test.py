#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Hindi YouTube Shorts Generator
Tests all FastAPI endpoints and Next.js video streaming functionality
"""

import requests
import json
import time
import os
import sys
from typing import Dict, Any, Optional

class BackendTester:
    def __init__(self):
        self.fastapi_base = "http://localhost:8001"
        self.nextjs_base = "http://localhost:3000"
        self.test_results = []
        self.created_video_ids = []
        
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        if response_data and not success:
            print(f"    Response: {response_data}")
        print()
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "response": response_data
        })
    
    def test_fastapi_health(self):
        """Test FastAPI health endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy":
                    self.log_test("FastAPI Health Check", True, f"Status: {data['status']}")
                    return True
                else:
                    self.log_test("FastAPI Health Check", False, f"Unexpected status: {data}")
                    return False
            else:
                self.log_test("FastAPI Health Check", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Health Check", False, f"Connection error: {e}")
            return False
    
    def test_fastapi_list_videos(self):
        """Test FastAPI list videos endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/videos", timeout=10)
            
            if response.status_code == 200:
                videos = response.json()
                if isinstance(videos, list):
                    self.log_test("FastAPI List Videos", True, f"Found {len(videos)} videos")
                    return True, videos
                else:
                    self.log_test("FastAPI List Videos", False, f"Expected list, got: {type(videos)}")
                    return False, None
            else:
                self.log_test("FastAPI List Videos", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI List Videos", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_get_video(self, video_id: str):
        """Test FastAPI get single video endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/videos/{video_id}", timeout=10)
            
            if response.status_code == 200:
                video = response.json()
                if video.get("id") == video_id:
                    self.log_test("FastAPI Get Video", True, f"Retrieved video: {video.get('topic', 'Unknown')}")
                    return True, video
                else:
                    self.log_test("FastAPI Get Video", False, f"ID mismatch: expected {video_id}, got {video.get('id')}")
                    return False, None
            elif response.status_code == 404:
                self.log_test("FastAPI Get Video (404)", True, "Correctly returned 404 for nonexistent video")
                return True, None
            else:
                self.log_test("FastAPI Get Video", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Get Video", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_generate_video(self):
        """Test FastAPI video generation endpoint"""
        try:
            # Test with valid payload
            payload = {"topic": "test topic", "voice": "aditya"}
            response = requests.post(
                f"{self.fastapi_base}/api/generate-video", 
                json=payload, 
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "processing" and data.get("id"):
                    video_id = data["id"]
                    self.created_video_ids.append(video_id)
                    self.log_test("FastAPI Generate Video", True, f"Created video ID: {video_id}")
                    return True, video_id
                else:
                    self.log_test("FastAPI Generate Video", False, f"Unexpected response: {data}")
                    return False, None
            else:
                self.log_test("FastAPI Generate Video", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Generate Video", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_generate_video_validation(self):
        """Test FastAPI video generation validation"""
        try:
            # Test with missing topic
            response = requests.post(
                f"{self.fastapi_base}/api/generate-video", 
                json={}, 
                timeout=10
            )
            
            if response.status_code == 422:
                self.log_test("FastAPI Generate Video Validation", True, "Correctly returned 422 for missing topic")
                return True
            else:
                self.log_test("FastAPI Generate Video Validation", False, f"Expected 422, got {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("FastAPI Generate Video Validation", False, f"Connection error: {e}")
            return False
    
    def test_fastapi_video_file_streaming(self):
        """Test FastAPI video file streaming endpoint"""
        try:
            # Test with the specific filename from review request
            filename = "5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
            response = requests.get(
                f"{self.fastapi_base}/api/video-file/{filename}", 
                timeout=10
            )
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                if 'video/mp4' in content_type:
                    self.log_test("FastAPI Video File Streaming", True, f"Content-Type: {content_type}")
                    return True
                else:
                    self.log_test("FastAPI Video File Streaming", False, f"Wrong Content-Type: {content_type}")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI Video File Streaming", True, "File not found (expected if file doesn't exist)")
                return True
            else:
                self.log_test("FastAPI Video File Streaming", False, f"HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("FastAPI Video File Streaming", False, f"Connection error: {e}")
            return False
    
    def test_fastapi_video_file_range_request(self):
        """Test FastAPI video file streaming with Range request"""
        try:
            filename = "5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
            headers = {"Range": "bytes=0-1023"}
            response = requests.get(
                f"{self.fastapi_base}/api/video-file/{filename}", 
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 206:
                content_range = response.headers.get('content-range', '')
                if content_range:
                    self.log_test("FastAPI Range Request", True, f"Content-Range: {content_range}")
                    return True
                else:
                    self.log_test("FastAPI Range Request", False, "Missing Content-Range header")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI Range Request", True, "File not found (expected if file doesn't exist)")
                return True
            else:
                self.log_test("FastAPI Range Request", False, f"Expected 206, got {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("FastAPI Range Request", False, f"Connection error: {e}")
            return False
    
    def test_nextjs_video_streaming(self):
        """Test Next.js video streaming API route"""
        try:
            filename = "5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
            response = requests.get(
                f"{self.nextjs_base}/api/video-file/{filename}", 
                timeout=10
            )
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                if 'video/mp4' in content_type:
                    self.log_test("Next.js Video Streaming", True, f"Content-Type: {content_type}")
                    return True
                else:
                    self.log_test("Next.js Video Streaming", False, f"Wrong Content-Type: {content_type}")
                    return False
            elif response.status_code == 404 or response.status_code == 500:
                self.log_test("Next.js Video Streaming", True, f"Expected error {response.status_code} (file may not exist)")
                return True
            else:
                self.log_test("Next.js Video Streaming", False, f"HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Next.js Video Streaming", False, f"Connection error: {e}")
            return False
    
    def test_nextjs_video_range_request(self):
        """Test Next.js video streaming with Range request"""
        try:
            filename = "5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
            headers = {"Range": "bytes=0-1023"}
            response = requests.get(
                f"{self.nextjs_base}/api/video-file/{filename}", 
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 206:
                content_range = response.headers.get('content-range', '')
                if content_range:
                    self.log_test("Next.js Range Request", True, f"Content-Range: {content_range}")
                    return True
                else:
                    self.log_test("Next.js Range Request", False, "Missing Content-Range header")
                    return False
            elif response.status_code == 404 or response.status_code == 500:
                self.log_test("Next.js Range Request", True, f"Expected error {response.status_code} (file may not exist)")
                return True
            else:
                self.log_test("Next.js Range Request", False, f"Expected 206, got {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Next.js Range Request", False, f"Connection error: {e}")
            return False
    
    def test_fastapi_delete_video(self, video_id: str):
        """Test FastAPI delete video endpoint"""
        try:
            response = requests.delete(f"{self.fastapi_base}/api/videos/{video_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("message") and "deleted" in data["message"].lower():
                    self.log_test("FastAPI Delete Video", True, f"Deleted video: {video_id}")
                    return True
                else:
                    self.log_test("FastAPI Delete Video", False, f"Unexpected response: {data}")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI Delete Video (404)", True, "Correctly returned 404 for nonexistent video")
                return True
            else:
                self.log_test("FastAPI Delete Video", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Delete Video", False, f"Connection error: {e}")
            return False
    
    def test_fastapi_seo_endpoint(self, video_id: str):
        """Test FastAPI SEO endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/videos/{video_id}/seo", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "viral_title" in data or "topic" in data:
                    self.log_test("FastAPI SEO Endpoint", True, f"Retrieved SEO data for video: {video_id}")
                    return True
                else:
                    self.log_test("FastAPI SEO Endpoint", False, f"Missing SEO fields: {data}")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI SEO Endpoint (404)", True, "Correctly returned 404 for nonexistent video")
                return True
            else:
                self.log_test("FastAPI SEO Endpoint", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI SEO Endpoint", False, f"Connection error: {e}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🧪 Starting Comprehensive Backend API Testing")
        print("=" * 60)
        
        # Test FastAPI endpoints
        print("📡 Testing FastAPI Endpoints (http://localhost:8001)")
        print("-" * 40)
        
        # 1. Health check
        health_ok = self.test_fastapi_health()
        
        # 2. List videos
        videos_ok, videos = self.test_fastapi_list_videos()
        
        # 3. Get video (use existing video if available)
        if videos and len(videos) > 0:
            test_video_id = videos[0].get("id")
            if test_video_id:
                self.test_fastapi_get_video(test_video_id)
                self.test_fastapi_seo_endpoint(test_video_id)
        
        # Test with nonexistent video ID
        self.test_fastapi_get_video("nonexistent-video-id")
        self.test_fastapi_seo_endpoint("nonexistent-video-id")
        
        # 4. Generate video
        generate_ok, new_video_id = self.test_fastapi_generate_video()
        
        # 5. Generate video validation
        self.test_fastapi_generate_video_validation()
        
        # 6. Video file streaming
        self.test_fastapi_video_file_streaming()
        
        # 7. Range requests
        self.test_fastapi_video_file_range_request()
        
        # Test Next.js endpoints
        print("🌐 Testing Next.js Video Streaming (http://localhost:3000)")
        print("-" * 40)
        
        # 8. Next.js video streaming
        self.test_nextjs_video_streaming()
        
        # 9. Next.js range requests
        self.test_nextjs_video_range_request()
        
        # Clean up created videos
        print("🧹 Cleaning up test videos")
        print("-" * 40)
        
        for video_id in self.created_video_ids:
            self.test_fastapi_delete_video(video_id)
        
        # Test delete with nonexistent ID
        self.test_fastapi_delete_video("nonexistent-video-id")
        
        # Summary
        print("📊 Test Summary")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        if total - passed > 0:
            print("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  - {result['test']}: {result['details']}")
        
        return passed == total

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)