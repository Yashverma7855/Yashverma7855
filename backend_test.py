#!/usr/bin/env python3
"""
Backend API Testing for Hindi YouTube Shorts Generator
Tests FastAPI endpoints directly on port 8001 and Next.js proxy routes on port 3000
"""

import asyncio
import json
import requests
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

# Test Configuration
FASTAPI_BASE_URL = "http://localhost:8001"
NEXTJS_BASE_URL = "http://localhost:3000"

class APITester:
    def __init__(self):
        self.test_results = []
        self.video_ids = []
        
    def log_result(self, test_name: str, success: bool, message: str, details: Optional[Dict] = None):
        """Log test result with timestamp"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name} - {message}")
        if details:
            print(f"   Details: {json.dumps(details, indent=2)}")
    
    def test_fastapi_health(self):
        """Test FastAPI health endpoint"""
        try:
            print("\n🔍 Testing FastAPI Health Endpoint...")
            response = requests.get(f"{FASTAPI_BASE_URL}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                expected_fields = ["status", "timestamp"]
                
                if data.get("status") == "healthy" and "timestamp" in data:
                    self.log_result(
                        "FastAPI Health Check",
                        True,
                        "Health endpoint returned correct response",
                        {"status_code": response.status_code, "response": data}
                    )
                else:
                    self.log_result(
                        "FastAPI Health Check",
                        False,
                        f"Invalid response format. Expected status='healthy' and timestamp field",
                        {"response": data}
                    )
            else:
                self.log_result(
                    "FastAPI Health Check",
                    False,
                    f"Non-200 status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI Health Check",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_fastapi_list_videos(self):
        """Test FastAPI list videos endpoint"""
        try:
            print("\n🔍 Testing FastAPI List Videos Endpoint...")
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos", timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if isinstance(data, list):
                    print(f"   Found {len(data)} videos in database")
                    
                    if len(data) > 0:
                        # Collect video IDs for later tests
                        self.video_ids = [video.get("id") for video in data if video.get("id")]
                        
                        # Check video object structure
                        sample_video = data[0]
                        required_fields = ["id", "topic", "status", "created_at", "updated_at"]
                        optional_fields = ["script_hindi", "video_url", "youtube_url", "error"]
                        
                        missing_fields = [field for field in required_fields if field not in sample_video]
                        
                        if not missing_fields:
                            self.log_result(
                                "FastAPI List Videos",
                                True,
                                f"Successfully retrieved {len(data)} videos with correct structure",
                                {
                                    "video_count": len(data),
                                    "sample_video_fields": list(sample_video.keys()),
                                    "collected_video_ids": len(self.video_ids)
                                }
                            )
                        else:
                            self.log_result(
                                "FastAPI List Videos",
                                False,
                                f"Missing required fields in video object: {missing_fields}",
                                {"sample_video": sample_video}
                            )
                    else:
                        self.log_result(
                            "FastAPI List Videos",
                            True,
                            "Empty video list returned (no videos in database)",
                            {"video_count": 0}
                        )
                else:
                    self.log_result(
                        "FastAPI List Videos",
                        False,
                        "Response is not a list",
                        {"response_type": type(data).__name__, "response": str(data)[:200]}
                    )
            else:
                self.log_result(
                    "FastAPI List Videos",
                    False,
                    f"Non-200 status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI List Videos",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_fastapi_get_video_by_id(self):
        """Test FastAPI get video by ID endpoint"""
        if not self.video_ids:
            self.log_result(
                "FastAPI Get Video by ID",
                False,
                "No video IDs available from previous test"
            )
            return
            
        try:
            print("\n🔍 Testing FastAPI Get Video by ID Endpoint...")
            video_id = self.video_ids[0]  # Use first available ID
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "topic", "status", "created_at", "updated_at"]
                
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields and data.get("id") == video_id:
                    self.log_result(
                        "FastAPI Get Video by ID",
                        True,
                        f"Successfully retrieved video {video_id}",
                        {"video_id": video_id, "video_topic": data.get("topic"), "status": data.get("status")}
                    )
                else:
                    self.log_result(
                        "FastAPI Get Video by ID",
                        False,
                        f"Invalid video object or ID mismatch. Missing fields: {missing_fields}",
                        {"expected_id": video_id, "actual_id": data.get("id"), "video": data}
                    )
            elif response.status_code == 404:
                self.log_result(
                    "FastAPI Get Video by ID",
                    False,
                    f"Video {video_id} not found (404)",
                    {"video_id": video_id, "response": response.text}
                )
            else:
                self.log_result(
                    "FastAPI Get Video by ID",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    {"video_id": video_id, "status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI Get Video by ID",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_fastapi_get_video_nonexistent(self):
        """Test FastAPI get video with nonexistent ID"""
        try:
            print("\n🔍 Testing FastAPI Get Video with Nonexistent ID...")
            fake_id = "00000000-0000-0000-0000-000000000000"
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{fake_id}", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "FastAPI Get Video - Nonexistent ID",
                    True,
                    "Correctly returned 404 for nonexistent video ID",
                    {"test_id": fake_id, "status_code": response.status_code}
                )
            else:
                self.log_result(
                    "FastAPI Get Video - Nonexistent ID",
                    False,
                    f"Expected 404, got {response.status_code}",
                    {"test_id": fake_id, "status_code": response.status_code, "response": response.text[:300]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI Get Video - Nonexistent ID",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_fastapi_generate_video(self):
        """Test FastAPI video generation endpoint - only immediate response"""
        try:
            print("\n🔍 Testing FastAPI Generate Video Endpoint...")
            test_topic = f"Machine Learning in Healthcare - Test {int(time.time())}"
            
            payload = {"topic": test_topic}
            response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "topic", "status", "message", "created_at"]
                
                missing_fields = [field for field in required_fields if field not in data]
                
                if (not missing_fields and 
                    data.get("topic") == test_topic and 
                    data.get("status") == "processing"):
                    
                    # Store the generated video ID for potential cleanup
                    generated_id = data.get("id")
                    if generated_id:
                        self.video_ids.append(generated_id)
                    
                    self.log_result(
                        "FastAPI Generate Video",
                        True,
                        "Video generation initiated successfully",
                        {
                            "generated_id": generated_id,
                            "topic": test_topic,
                            "status": data.get("status"),
                            "message": data.get("message")
                        }
                    )
                else:
                    self.log_result(
                        "FastAPI Generate Video",
                        False,
                        f"Invalid response format. Missing fields: {missing_fields}",
                        {"expected_topic": test_topic, "response": data}
                    )
            elif response.status_code == 409:
                # Duplicate topic - this is expected behavior
                data = response.json()
                self.log_result(
                    "FastAPI Generate Video",
                    True,
                    "Duplicate topic correctly rejected with 409 status",
                    {"topic": test_topic, "response": data}
                )
            else:
                self.log_result(
                    "FastAPI Generate Video",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    {"topic": test_topic, "status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI Generate Video",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_fastapi_generate_video_empty_topic(self):
        """Test FastAPI video generation with empty topic"""
        try:
            print("\n🔍 Testing FastAPI Generate Video with Empty Topic...")
            
            payload = {"topic": ""}
            response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload,
                timeout=10
            )
            
            # Should return validation error
            if response.status_code >= 400:
                self.log_result(
                    "FastAPI Generate Video - Empty Topic",
                    True,
                    f"Correctly rejected empty topic with status {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:300]}
                )
            else:
                self.log_result(
                    "FastAPI Generate Video - Empty Topic",
                    False,
                    f"Should have rejected empty topic, got status {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "FastAPI Generate Video - Empty Topic",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_nextjs_proxy_videos(self):
        """Test Next.js proxy for videos endpoint"""
        try:
            print("\n🔍 Testing Next.js Proxy - List Videos...")
            response = requests.get(f"{NEXTJS_BASE_URL}/api/videos", timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if isinstance(data, list):
                    self.log_result(
                        "Next.js Proxy - List Videos",
                        True,
                        f"Proxy successfully returned {len(data)} videos",
                        {"video_count": len(data), "status_code": response.status_code}
                    )
                else:
                    self.log_result(
                        "Next.js Proxy - List Videos",
                        False,
                        "Proxy response is not a list",
                        {"response_type": type(data).__name__, "response": str(data)[:200]}
                    )
            else:
                self.log_result(
                    "Next.js Proxy - List Videos",
                    False,
                    f"Non-200 status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "Next.js Proxy - List Videos",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def test_nextjs_proxy_video_by_id(self):
        """Test Next.js proxy for video by ID endpoint"""
        if not self.video_ids:
            self.log_result(
                "Next.js Proxy - Get Video by ID",
                False,
                "No video IDs available from previous tests"
            )
            return
            
        try:
            print("\n🔍 Testing Next.js Proxy - Get Video by ID...")
            video_id = self.video_ids[0]
            response = requests.get(f"{NEXTJS_BASE_URL}/api/videos/{video_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("id") == video_id:
                    self.log_result(
                        "Next.js Proxy - Get Video by ID",
                        True,
                        f"Proxy successfully retrieved video {video_id}",
                        {"video_id": video_id, "topic": data.get("topic"), "status": data.get("status")}
                    )
                else:
                    self.log_result(
                        "Next.js Proxy - Get Video by ID",
                        False,
                        f"ID mismatch or invalid response",
                        {"expected_id": video_id, "actual_id": data.get("id")}
                    )
            else:
                self.log_result(
                    "Next.js Proxy - Get Video by ID",
                    False,
                    f"Non-200 status code: {response.status_code}",
                    {"video_id": video_id, "status_code": response.status_code, "response": response.text[:500]}
                )
                
        except Exception as e:
            self.log_result(
                "Next.js Proxy - Get Video by ID",
                False,
                f"Exception occurred: {str(e)}"
            )
    
    def run_all_tests(self):
        """Run all backend API tests"""
        print("="*80)
        print("🚀 Starting Hindi YouTube Shorts Generator Backend API Tests")
        print("="*80)
        
        # Test FastAPI endpoints directly
        print("\n📋 TESTING FASTAPI ENDPOINTS (PORT 8001)")
        print("-" * 50)
        self.test_fastapi_health()
        self.test_fastapi_list_videos()
        self.test_fastapi_get_video_by_id()
        self.test_fastapi_get_video_nonexistent()
        self.test_fastapi_generate_video()
        self.test_fastapi_generate_video_empty_topic()
        
        # Test Next.js proxy endpoints
        print("\n📋 TESTING NEXT.JS PROXY ENDPOINTS (PORT 3000)")
        print("-" * 50)
        self.test_nextjs_proxy_videos()
        self.test_nextjs_proxy_video_by_id()
        
        # Summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*80)
        print("📊 TEST SUMMARY")
        print("="*80)
        
        passed = sum(1 for result in self.test_results if result["success"])
        failed = len(self.test_results) - passed
        
        print(f"Total Tests: {len(self.test_results)}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {(passed/len(self.test_results)*100):.1f}%")
        
        if failed > 0:
            print("\n🚨 FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['message']}")
        
        print("\n📝 DETAILED RESULTS:")
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"   {status} {result['test']}")
        
        return passed, failed

if __name__ == "__main__":
    tester = APITester()
    tester.run_all_tests()