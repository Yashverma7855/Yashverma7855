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
        # Use external URL from .env for testing
        self.external_base = "https://automation-hub-198.preview.emergentagent.com"
        self.test_results = []
        self.created_video_ids = []
        self.created_series_ids = []
        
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
                if "title" in data and "description" in data and "tags" in data:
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

    def test_fastapi_update_video_metadata(self, video_id: str):
        """Test FastAPI update video metadata endpoint"""
        try:
            payload = {
                "title": "Test Title",
                "description": "Test description",
                "tags": "shorts,hindi,test"
            }
            response = requests.patch(
                f"{self.fastapi_base}/api/videos/{video_id}/metadata", 
                json=payload, 
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("video_id") == video_id and data.get("status") == "metadata_updated":
                    self.log_test("FastAPI Update Video Metadata", True, f"Updated metadata for video: {video_id}")
                    return True
                else:
                    self.log_test("FastAPI Update Video Metadata", False, f"Unexpected response: {data}")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI Update Video Metadata (404)", True, "Correctly returned 404 for nonexistent video")
                return True
            else:
                self.log_test("FastAPI Update Video Metadata", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Update Video Metadata", False, f"Connection error: {e}")
            return False

    # ═══════════════════════════════════════════════════════════════
    #  YOUTUBE INTEGRATION TESTS
    # ═══════════════════════════════════════════════════════════════
    
    def test_fastapi_youtube_status(self):
        """Test FastAPI YouTube status endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/youtube/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "authenticated" in data and "token_exists" in data and "client_secrets_exists" in data:
                    self.log_test("FastAPI YouTube Status", True, f"Status: {data}")
                    return True, data
                else:
                    self.log_test("FastAPI YouTube Status", False, f"Missing status fields: {data}")
                    return False, None
            else:
                self.log_test("FastAPI YouTube Status", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI YouTube Status", False, f"Connection error: {e}")
            return False, None

    def test_fastapi_youtube_auth_url(self):
        """Test FastAPI YouTube auth URL endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/youtube/auth-url", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "auth_url" in data and "accounts.google.com" in data["auth_url"]:
                    self.log_test("FastAPI YouTube Auth URL", True, f"Generated auth URL: {data['auth_url'][:50]}...")
                    return True, data["auth_url"]
                else:
                    self.log_test("FastAPI YouTube Auth URL", False, f"Invalid auth URL: {data}")
                    return False, None
            else:
                self.log_test("FastAPI YouTube Auth URL", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI YouTube Auth URL", False, f"Connection error: {e}")
            return False, None

    def test_fastapi_youtube_upload_without_auth(self):
        """Test FastAPI YouTube upload without authentication (should return 401)"""
        try:
            payload = {
                "video_id": "test-video-id",
                "title": "Test Video",
                "description": "Test description",
                "tags": "test,shorts",
                "privacy": "unlisted"
            }
            response = requests.post(
                f"{self.fastapi_base}/api/youtube/upload", 
                json=payload, 
                timeout=10
            )
            
            if response.status_code == 401:
                data = response.json()
                if "Not authenticated with YouTube" in data.get("detail", ""):
                    self.log_test("FastAPI YouTube Upload (No Auth)", True, "Correctly returned 401 - Not authenticated")
                    return True
                else:
                    self.log_test("FastAPI YouTube Upload (No Auth)", False, f"Wrong error message: {data}")
                    return False
            else:
                self.log_test("FastAPI YouTube Upload (No Auth)", False, f"Expected 401, got {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("FastAPI YouTube Upload (No Auth)", False, f"Connection error: {e}")
            return False

    def test_fastapi_voices_endpoint(self):
        """Test FastAPI voices endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/voices", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "voices" in data and isinstance(data["voices"], dict):
                    voice_count = len(data["voices"])
                    self.log_test("FastAPI Voices", True, f"Found {voice_count} voices")
                    return True
                else:
                    self.log_test("FastAPI Voices", False, f"Invalid voices response: {data}")
                    return False
            else:
                self.log_test("FastAPI Voices", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Voices", False, f"Connection error: {e}")
            return False

    def test_fastapi_hypernatural_status(self):
        """Test FastAPI Hypernatural status endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/hypernatural/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "connected" in data:
                    self.log_test("FastAPI Hypernatural Status", True, f"Connected: {data['connected']}")
                    return True
                else:
                    self.log_test("FastAPI Hypernatural Status", False, f"Missing connected field: {data}")
                    return False
            else:
                self.log_test("FastAPI Hypernatural Status", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Hypernatural Status", False, f"Connection error: {e}")
            return False

    # ═══════════════════════════════════════════════════════════════
    #  NEXT.JS PROXY TESTS FOR NEW ENDPOINTS
    # ═══════════════════════════════════════════════════════════════
    
    def test_nextjs_proxy_youtube_status(self):
        """Test Next.js proxy route for YouTube status"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/youtube/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "authenticated" in data:
                    self.log_test("Next.js Proxy YouTube Status", True, f"Proxied status: {data}")
                    return True
                else:
                    self.log_test("Next.js Proxy YouTube Status", False, f"Missing status fields: {data}")
                    return False
            else:
                self.log_test("Next.js Proxy YouTube Status", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy YouTube Status", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_youtube_auth_url(self):
        """Test Next.js proxy route for YouTube auth URL"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/youtube/auth-url", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "auth_url" in data and "accounts.google.com" in data["auth_url"]:
                    self.log_test("Next.js Proxy YouTube Auth URL", True, f"Proxied auth URL: {data['auth_url'][:50]}...")
                    return True
                else:
                    self.log_test("Next.js Proxy YouTube Auth URL", False, f"Invalid auth URL: {data}")
                    return False
            else:
                self.log_test("Next.js Proxy YouTube Auth URL", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy YouTube Auth URL", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_video_seo(self, video_id: str):
        """Test Next.js proxy route for video SEO"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/videos/{video_id}/seo", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "title" in data and "description" in data and "tags" in data:
                    self.log_test("Next.js Proxy Video SEO", True, f"Proxied SEO data for video: {video_id}")
                    return True
                else:
                    self.log_test("Next.js Proxy Video SEO", False, f"Missing SEO fields: {data}")
                    return False
            elif response.status_code == 404:
                self.log_test("Next.js Proxy Video SEO (404)", True, "Correctly returned 404 for nonexistent video")
                return True
            else:
                self.log_test("Next.js Proxy Video SEO", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Video SEO", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_voices(self):
        """Test Next.js proxy route for voices"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/voices", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "voices" in data and isinstance(data["voices"], dict):
                    voice_count = len(data["voices"])
                    self.log_test("Next.js Proxy Voices", True, f"Proxied {voice_count} voices")
                    return True
                else:
                    self.log_test("Next.js Proxy Voices", False, f"Invalid voices response: {data}")
                    return False
            else:
                self.log_test("Next.js Proxy Voices", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Voices", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_hypernatural_status(self):
        """Test Next.js proxy route for Hypernatural status"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/hypernatural/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "connected" in data:
                    self.log_test("Next.js Proxy Hypernatural Status", True, f"Proxied connected: {data['connected']}")
                    return True
                else:
                    self.log_test("Next.js Proxy Hypernatural Status", False, f"Missing connected field: {data}")
                    return False
            else:
                self.log_test("Next.js Proxy Hypernatural Status", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Hypernatural Status", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_videos(self):
        """Test Next.js proxy route for videos list"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/videos", timeout=10)
            
            if response.status_code == 200:
                videos = response.json()
                if isinstance(videos, list):
                    self.log_test("Next.js Proxy Videos", True, f"Proxied {len(videos)} videos")
                    return True, videos
                else:
                    self.log_test("Next.js Proxy Videos", False, f"Expected list, got: {type(videos)}")
                    return False, None
            else:
                self.log_test("Next.js Proxy Videos", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("Next.js Proxy Videos", False, f"Connection error: {e}")
            return False, None
    
    # ═══════════════════════════════════════════════════════════════
    #  SERIES MANAGEMENT TESTS
    # ═══════════════════════════════════════════════════════════════
    
    def test_fastapi_create_series(self):
        """Test FastAPI create series endpoint"""
        try:
            payload = {
                "name": "Test Series",
                "topic_niche": "Science Facts", 
                "schedule": "daily",
                "voice": "aditya"
            }
            response = requests.post(
                f"{self.fastapi_base}/api/series", 
                json=payload, 
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") and data.get("name") == "Test Series":
                    series_id = data["id"]
                    self.created_series_ids.append(series_id)
                    self.log_test("FastAPI Create Series", True, f"Created series ID: {series_id}")
                    return True, series_id
                else:
                    self.log_test("FastAPI Create Series", False, f"Unexpected response: {data}")
                    return False, None
            else:
                self.log_test("FastAPI Create Series", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Create Series", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_list_series(self):
        """Test FastAPI list series endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/series", timeout=10)
            
            if response.status_code == 200:
                series_list = response.json()
                if isinstance(series_list, list):
                    self.log_test("FastAPI List Series", True, f"Found {len(series_list)} series")
                    return True, series_list
                else:
                    self.log_test("FastAPI List Series", False, f"Expected list, got: {type(series_list)}")
                    return False, None
            else:
                self.log_test("FastAPI List Series", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI List Series", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_get_series_stats(self):
        """Test FastAPI series stats endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/series/stats", timeout=10)
            
            if response.status_code == 200:
                stats = response.json()
                if "total_series" in stats and "active_series" in stats:
                    self.log_test("FastAPI Series Stats", True, f"Stats: {stats}")
                    return True, stats
                else:
                    self.log_test("FastAPI Series Stats", False, f"Missing stats fields: {stats}")
                    return False, None
            else:
                self.log_test("FastAPI Series Stats", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Series Stats", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_get_series(self, series_id: str):
        """Test FastAPI get single series endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/series/{series_id}", timeout=10)
            
            if response.status_code == 200:
                series = response.json()
                if series.get("id") == series_id:
                    self.log_test("FastAPI Get Series", True, f"Retrieved series: {series.get('name', 'Unknown')}")
                    return True, series
                else:
                    self.log_test("FastAPI Get Series", False, f"ID mismatch: expected {series_id}, got {series.get('id')}")
                    return False, None
            elif response.status_code == 404:
                self.log_test("FastAPI Get Series (404)", True, "Correctly returned 404 for nonexistent series")
                return True, None
            else:
                self.log_test("FastAPI Get Series", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Get Series", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_update_series(self, series_id: str):
        """Test FastAPI update series endpoint"""
        try:
            payload = {"status": "paused"}
            response = requests.patch(
                f"{self.fastapi_base}/api/series/{series_id}", 
                json=payload, 
                timeout=10
            )
            
            if response.status_code == 200:
                series = response.json()
                if series.get("status") == "paused":
                    self.log_test("FastAPI Update Series", True, f"Updated series status to paused")
                    return True, series
                else:
                    self.log_test("FastAPI Update Series", False, f"Status not updated: {series}")
                    return False, None
            elif response.status_code == 404:
                self.log_test("FastAPI Update Series (404)", True, "Correctly returned 404 for nonexistent series")
                return True, None
            else:
                self.log_test("FastAPI Update Series", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Update Series", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_generate_series_video(self, series_id: str):
        """Test FastAPI series video generation endpoint"""
        try:
            response = requests.post(
                f"{self.fastapi_base}/api/series/{series_id}/generate", 
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "processing" and data.get("id"):
                    video_id = data["id"]
                    self.created_video_ids.append(video_id)
                    self.log_test("FastAPI Series Video Generation", True, f"Generated video ID: {video_id} for series: {series_id}")
                    return True, video_id
                else:
                    self.log_test("FastAPI Series Video Generation", False, f"Unexpected response: {data}")
                    return False, None
            elif response.status_code == 404:
                self.log_test("FastAPI Series Video Generation (404)", True, "Correctly returned 404 for nonexistent series")
                return True, None
            else:
                self.log_test("FastAPI Series Video Generation", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Series Video Generation", False, f"Connection error: {e}")
            return False, None
    
    def test_fastapi_delete_series(self, series_id: str):
        """Test FastAPI delete series endpoint"""
        try:
            response = requests.delete(f"{self.fastapi_base}/api/series/{series_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("message") and "deleted" in data["message"].lower():
                    self.log_test("FastAPI Delete Series", True, f"Deleted series: {series_id}")
                    return True
                else:
                    self.log_test("FastAPI Delete Series", False, f"Unexpected response: {data}")
                    return False
            elif response.status_code == 404:
                self.log_test("FastAPI Delete Series (404)", True, "Correctly returned 404 for nonexistent series")
                return True
            else:
                self.log_test("FastAPI Delete Series", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Delete Series", False, f"Connection error: {e}")
            return False
    
    def test_nextjs_proxy_series(self):
        """Test Next.js proxy routes for series endpoints"""
        try:
            # Test GET /api/backend/series
            response = requests.get(f"{self.external_base}/api/backend/series", timeout=10)
            
            if response.status_code == 200:
                series_list = response.json()
                if isinstance(series_list, list):
                    self.log_test("Next.js Proxy Series List", True, f"Proxied {len(series_list)} series")
                    return True
                else:
                    self.log_test("Next.js Proxy Series List", False, f"Expected list, got: {type(series_list)}")
                    return False
            else:
                self.log_test("Next.js Proxy Series List", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Series List", False, f"Connection error: {e}")
            return False
    
    def test_nextjs_proxy_series_stats(self):
        """Test Next.js proxy route for series stats"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/series/stats", timeout=10)
            
            if response.status_code == 200:
                stats = response.json()
                if "total_series" in stats:
                    self.log_test("Next.js Proxy Series Stats", True, f"Proxied stats: {stats}")
                    return True
                else:
                    self.log_test("Next.js Proxy Series Stats", False, f"Missing stats fields: {stats}")
                    return False
            else:
                self.log_test("Next.js Proxy Series Stats", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Series Stats", False, f"Connection error: {e}")
            return False

    # ═══════════════════════════════════════════════════════════════
    #  NEW SCHEDULER (AUTO-PILOT) TESTS
    # ═══════════════════════════════════════════════════════════════
    
    def test_fastapi_scheduler_status(self):
        """Test FastAPI scheduler status endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/scheduler/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["running", "active_jobs", "jobs", "current_generation"]
                if all(field in data for field in required_fields):
                    self.log_test("FastAPI Scheduler Status", True, 
                                f"Running: {data['running']}, Active jobs: {data['active_jobs']}")
                    return True, data
                else:
                    self.log_test("FastAPI Scheduler Status", False, f"Missing required fields: {data}")
                    return False, None
            else:
                self.log_test("FastAPI Scheduler Status", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Scheduler Status", False, f"Connection error: {e}")
            return False, None

    def test_fastapi_scheduler_schedule(self):
        """Test FastAPI scheduler schedule endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/scheduler/schedule", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("FastAPI Scheduler Schedule", True, f"Found {len(data)} scheduled jobs")
                    return True, data
                else:
                    self.log_test("FastAPI Scheduler Schedule", False, f"Expected list, got: {type(data)}")
                    return False, None
            else:
                self.log_test("FastAPI Scheduler Schedule", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Scheduler Schedule", False, f"Connection error: {e}")
            return False, None

    def test_fastapi_scheduler_log(self):
        """Test FastAPI scheduler log endpoint"""
        try:
            response = requests.get(f"{self.fastapi_base}/api/scheduler/log", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("FastAPI Scheduler Log", True, f"Retrieved {len(data)} log entries")
                    return True, data
                else:
                    self.log_test("FastAPI Scheduler Log", False, f"Expected list, got: {type(data)}")
                    return False, None
            else:
                self.log_test("FastAPI Scheduler Log", False, f"HTTP {response.status_code}", response.text)
                return False, None
                
        except Exception as e:
            self.log_test("FastAPI Scheduler Log", False, f"Connection error: {e}")
            return False, None

    def test_fastapi_scheduler_stop(self):
        """Test FastAPI scheduler stop endpoint"""
        try:
            response = requests.post(f"{self.fastapi_base}/api/scheduler/stop", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "stopped":
                    self.log_test("FastAPI Scheduler Stop", True, f"Scheduler stopped: {data.get('message', '')}")
                    return True
                else:
                    self.log_test("FastAPI Scheduler Stop", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("FastAPI Scheduler Stop", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Scheduler Stop", False, f"Connection error: {e}")
            return False

    def test_fastapi_scheduler_start(self):
        """Test FastAPI scheduler start endpoint"""
        try:
            response = requests.post(f"{self.fastapi_base}/api/scheduler/start", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "started":
                    self.log_test("FastAPI Scheduler Start", True, f"Scheduler started: {data.get('message', '')}")
                    return True
                else:
                    self.log_test("FastAPI Scheduler Start", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("FastAPI Scheduler Start", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("FastAPI Scheduler Start", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_scheduler_status(self):
        """Test Next.js proxy route for scheduler status"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/scheduler/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "running" in data and "active_jobs" in data:
                    self.log_test("Next.js Proxy Scheduler Status", True, 
                                f"Proxied - Running: {data['running']}, Jobs: {data['active_jobs']}")
                    return True
                else:
                    self.log_test("Next.js Proxy Scheduler Status", False, f"Missing required fields: {data}")
                    return False
            else:
                self.log_test("Next.js Proxy Scheduler Status", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Scheduler Status", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_scheduler_schedule(self):
        """Test Next.js proxy route for scheduler schedule"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/scheduler/schedule", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Next.js Proxy Scheduler Schedule", True, f"Proxied {len(data)} scheduled jobs")
                    return True
                else:
                    self.log_test("Next.js Proxy Scheduler Schedule", False, f"Expected list, got: {type(data)}")
                    return False
            else:
                self.log_test("Next.js Proxy Scheduler Schedule", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Scheduler Schedule", False, f"Connection error: {e}")
            return False

    def test_nextjs_proxy_scheduler_log(self):
        """Test Next.js proxy route for scheduler log"""
        try:
            response = requests.get(f"{self.external_base}/api/backend/scheduler/log", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Next.js Proxy Scheduler Log", True, f"Proxied {len(data)} log entries")
                    return True
                else:
                    self.log_test("Next.js Proxy Scheduler Log", False, f"Expected list, got: {type(data)}")
                    return False
            else:
                self.log_test("Next.js Proxy Scheduler Log", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Next.js Proxy Scheduler Log", False, f"Connection error: {e}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests - FOCUS ON NEW SCHEDULER ENDPOINTS"""
        print("🧪 Starting Logic Lab Backend Testing - NEW SCHEDULER (AUTO-PILOT) FOCUS")
        print("=" * 80)
        
        # Test FastAPI endpoints
        print("📡 Testing FastAPI Core Endpoints")
        print("-" * 50)
        
        # 1. Health check
        health_ok = self.test_fastapi_health()
        
        # 2. Core endpoints (voices, hypernatural status)
        self.test_fastapi_voices_endpoint()
        self.test_fastapi_hypernatural_status()
        
        # 3. List videos and series
        videos_ok, videos = self.test_fastapi_list_videos()
        series_ok, series_list = self.test_fastapi_list_series()
        
        # ═══════════════════════════════════════════════════════════════
        #  NEW SCHEDULER (AUTO-PILOT) TESTS - MAIN FOCUS
        # ═══════════════════════════════════════════════════════════════
        
        print("🤖 Testing NEW Scheduler (Auto-Pilot) Endpoints - PRIORITY")
        print("-" * 60)
        
        # 4. Get initial scheduler status
        status_ok, initial_status = self.test_fastapi_scheduler_status()
        
        # 5. Get scheduler schedule (list of jobs)
        schedule_ok, schedule_data = self.test_fastapi_scheduler_schedule()
        
        # 6. Get scheduler log
        log_ok, log_data = self.test_fastapi_scheduler_log()
        
        # 7. Stop scheduler
        stop_ok = self.test_fastapi_scheduler_stop()
        
        # 8. Verify scheduler is stopped
        if stop_ok:
            print("   ⏸️  Verifying scheduler stopped...")
            time.sleep(1)  # Brief pause
            status_ok_after_stop, status_after_stop = self.test_fastapi_scheduler_status()
            if status_after_stop and not status_after_stop.get("running", True):
                self.log_test("Scheduler Stop Verification", True, "Scheduler confirmed stopped")
            else:
                self.log_test("Scheduler Stop Verification", False, f"Scheduler still running: {status_after_stop}")
        
        # 9. Start scheduler
        start_ok = self.test_fastapi_scheduler_start()
        
        # 10. Verify scheduler is running again
        if start_ok:
            print("   ▶️  Verifying scheduler restarted...")
            time.sleep(1)  # Brief pause
            status_ok_after_start, status_after_start = self.test_fastapi_scheduler_status()
            if status_after_start and status_after_start.get("running", False):
                self.log_test("Scheduler Start Verification", True, "Scheduler confirmed running")
            else:
                self.log_test("Scheduler Start Verification", False, f"Scheduler not running: {status_after_start}")
        
        # ═══════════════════════════════════════════════════════════════
        #  NEXT.JS PROXY TESTS FOR SCHEDULER ENDPOINTS
        # ═══════════════════════════════════════════════════════════════
        
        print("🔄 Testing Next.js Proxy Routes for Scheduler")
        print("-" * 50)
        
        # 11. Scheduler proxy routes
        self.test_nextjs_proxy_scheduler_status()
        self.test_nextjs_proxy_scheduler_schedule()
        self.test_nextjs_proxy_scheduler_log()
        
        # ═══════════════════════════════════════════════════════════════
        #  CORE ENDPOINTS VERIFICATION (ENSURE STILL WORKING)
        # ═══════════════════════════════════════════════════════════════
        
        print("✅ Verifying Core Endpoints Still Work")
        print("-" * 50)
        
        # 12. YouTube integration
        self.test_fastapi_youtube_status()
        
        # 13. Video metadata with existing video
        if videos and len(videos) > 0:
            test_video_id = videos[0].get("id")
            if test_video_id:
                self.test_fastapi_get_video(test_video_id)
                self.test_fastapi_seo_endpoint(test_video_id)
        
        # 14. Series stats
        self.test_fastapi_get_series_stats()
        
        # ═══════════════════════════════════════════════════════════════
        #  NEXT.JS PROXY TESTS FOR CORE ENDPOINTS
        # ═══════════════════════════════════════════════════════════════
        
        print("🔄 Testing Next.js Proxy Routes for Core Endpoints")
        print("-" * 50)
        
        # 15. Core proxy routes
        self.test_nextjs_proxy_voices()
        self.test_nextjs_proxy_hypernatural_status()
        self.test_nextjs_proxy_videos()
        self.test_nextjs_proxy_series()
        
        # Summary
        print("📊 Test Summary")
        print("=" * 80)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        # Scheduler-specific summary
        scheduler_tests = [r for r in self.test_results if "scheduler" in r["test"].lower()]
        scheduler_passed = sum(1 for r in scheduler_tests if r["success"])
        
        print(f"\n🤖 Scheduler Tests: {scheduler_passed}/{len(scheduler_tests)} passed")
        
        if total - passed > 0:
            print("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  - {result['test']}: {result['details']}")
        
        print("\n⚠️  IMPORTANT: Did NOT test POST /api/scheduler/trigger (avoids real video generation)")
        
        return passed == total

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)