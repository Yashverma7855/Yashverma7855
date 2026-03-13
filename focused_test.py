#!/usr/bin/env python3
"""
Focused Backend API Testing for Review Request
Tests specific endpoints mentioned with proper timeout handling
"""

import requests
import time
import json
from datetime import datetime

# Test Configuration  
FASTAPI_BASE_URL = "http://localhost:8001"
EXTERNAL_BASE_URL = "https://hindi-content-studio-1.preview.emergentagent.com"
COMPLETED_VIDEO_ID = "f3be0dd2-7463-4359-affe-6d54f3b16dd6"

class FocusedTester:
    def __init__(self):
        self.results = []
        self.video_ids = []
        
    def log_result(self, test_name: str, success: bool, message: str, details: dict = None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        print(f"   {message}")
        if details:
            print(f"   Details: {details}")
        print()
        
        self.results.append({
            "test": test_name,
            "success": success,
            "message": message
        })
        return success
    
    def test_basic_endpoints(self):
        """Test basic endpoints that work"""
        success_count = 0
        
        # 1. Health check
        try:
            response = requests.get(f"{FASTAPI_BASE_URL}/health", timeout=10)
            if response.status_code == 200 and response.json().get("status") == "healthy":
                success_count += self.log_result(
                    "GET /health", True, 
                    'Returns {"status": "healthy"}',
                    response.json()
                )
            else:
                self.log_result("GET /health", False, f"Unexpected response: {response.json()}")
        except Exception as e:
            self.log_result("GET /health", False, f"Exception: {str(e)}")
        
        # 2. List videos
        try:
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos", timeout=15)
            if response.status_code == 200:
                videos = response.json()
                self.video_ids = [v.get("id") for v in videos if v.get("id")]
                success_count += self.log_result(
                    "GET /api/videos", True, 
                    f"Returns list of {len(videos)} videos",
                    {"count": len(videos), "has_completed_video": COMPLETED_VIDEO_ID in self.video_ids}
                )
            else:
                self.log_result("GET /api/videos", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/videos", False, f"Exception: {str(e)}")
            
        # 3. Get specific video
        try:
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}", timeout=10)
            if response.status_code == 200:
                video = response.json()
                success_count += self.log_result(
                    "GET /api/videos/{id}", True,
                    f"Returns video data for {COMPLETED_VIDEO_ID}",
                    {"topic": video.get("topic"), "status": video.get("status")}
                )
            else:
                self.log_result("GET /api/videos/{id}", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/videos/{id}", False, f"Exception: {str(e)}")
            
        return success_count
    
    def test_generation_endpoint(self):
        """Test video generation"""
        success_count = 0
        
        try:
            payload = {"topic": "test clock history"}
            response = requests.post(f"{FASTAPI_BASE_URL}/api/generate-video", json=payload, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "processing":
                    success_count += self.log_result(
                        "POST /api/generate-video", True,
                        "Successfully starts video generation",
                        {"id": data.get("id"), "topic": data.get("topic")}
                    )
                    return success_count, data.get("id")
                else:
                    self.log_result("POST /api/generate-video", False, f"Wrong status: {data.get('status')}")
            elif response.status_code == 409:
                success_count += self.log_result(
                    "POST /api/generate-video", True,
                    "Correctly handles duplicate topic (409)",
                    {"status_code": 409}
                )
            else:
                self.log_result("POST /api/generate-video", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("POST /api/generate-video", False, f"Exception: {str(e)}")
            
        return success_count, None
    
    def test_delete_workflow(self, test_video_id):
        """Test delete workflow"""
        success_count = 0
        
        if not test_video_id:
            # Create a new test video
            try:
                payload = {"topic": f"Delete Test {int(time.time())}"}
                response = requests.post(f"{FASTAPI_BASE_URL}/api/generate-video", json=payload, timeout=15)
                if response.status_code == 200:
                    test_video_id = response.json().get("id")
                    print(f"   Created test video: {test_video_id}")
            except Exception as e:
                self.log_result("DELETE workflow", False, f"Could not create test video: {str(e)}")
                return success_count
        
        if test_video_id:
            try:
                # Delete the video
                response = requests.delete(f"{FASTAPI_BASE_URL}/api/videos/{test_video_id}", timeout=15)
                if response.status_code == 200:
                    # Verify it's gone
                    verify_response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{test_video_id}", timeout=10)
                    if verify_response.status_code == 404:
                        success_count += self.log_result(
                            "DELETE /api/videos/{id}", True,
                            "Successfully deletes video and returns 404 on verification",
                            {"deleted_id": test_video_id}
                        )
                    else:
                        self.log_result("DELETE /api/videos/{id}", False, f"Video still exists after delete")
                elif response.status_code == 404:
                    success_count += self.log_result(
                        "DELETE /api/videos/{id}", True,
                        "Correctly returns 404 for non-existent video",
                        {"test_id": test_video_id}
                    )
                else:
                    self.log_result("DELETE /api/videos/{id}", False, f"Delete status: {response.status_code}")
            except Exception as e:
                self.log_result("DELETE /api/videos/{id}", False, f"Exception: {str(e)}")
        
        return success_count
    
    def test_new_seo_endpoints(self):
        """Test NEW SEO endpoints"""
        success_count = 0
        
        # Test SEO data endpoint
        try:
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/seo", timeout=30)
            if response.status_code == 200:
                data = response.json()
                required_fields = ["viral_title", "description", "hashtags", "script"]
                if all(field in data for field in required_fields):
                    success_count += self.log_result(
                        "GET /api/videos/{id}/seo", True,
                        "Returns SEO data with all required fields",
                        {
                            "viral_title": data.get("viral_title", "")[:50] + "...",
                            "hashtags_count": len(data.get("hashtags", [])),
                            "has_script": bool(data.get("script"))
                        }
                    )
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_result("GET /api/videos/{id}/seo", False, f"Missing fields: {missing}")
            else:
                self.log_result("GET /api/videos/{id}/seo", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/videos/{id}/seo", False, f"Exception: {str(e)}")
        
        # Test SEO download endpoint
        try:
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/download-seo", 
                                 timeout=30, stream=True)
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '').lower()
                if 'application/zip' in content_type:
                    # Get content length
                    content = b""
                    for chunk in response.iter_content(chunk_size=8192):
                        content += chunk
                        if len(content) > 1024 * 1024:  # 1MB limit for testing
                            break
                    
                    success_count += self.log_result(
                        "GET /api/videos/{id}/download-seo", True,
                        f"Returns ZIP file ({len(content):,} bytes)",
                        {
                            "content_type": content_type,
                            "size_bytes": len(content),
                            "filename": response.headers.get('content-disposition', '')
                        }
                    )
                else:
                    self.log_result("GET /api/videos/{id}/download-seo", False, f"Wrong content type: {content_type}")
            else:
                self.log_result("GET /api/videos/{id}/download-seo", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/videos/{id}/download-seo", False, f"Exception: {str(e)}")
        
        # Test SEO with nonexistent ID
        try:
            fake_id = "00000000-0000-0000-0000-000000000000"
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{fake_id}/seo", timeout=15)
            if response.status_code == 404:
                success_count += self.log_result(
                    "GET /api/videos/{nonexistent_id}/seo", True,
                    "Correctly returns 404 for nonexistent video",
                    {"test_id": fake_id}
                )
            else:
                self.log_result("GET /api/videos/{nonexistent_id}/seo", False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/videos/{nonexistent_id}/seo", False, f"Exception: {str(e)}")
        
        return success_count
    
    def test_external_proxy(self):
        """Test external proxy endpoints"""
        success_count = 0
        
        # Test proxy list videos
        try:
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos", timeout=30)
            if response.status_code == 200:
                videos = response.json()
                if isinstance(videos, list):
                    success_count += self.log_result(
                        "External Proxy - GET /api/backend/videos", True,
                        f"Successfully proxied and returned {len(videos)} videos",
                        {"video_count": len(videos)}
                    )
                else:
                    self.log_result("External Proxy - GET /api/backend/videos", False, "Response not a list")
            else:
                self.log_result("External Proxy - GET /api/backend/videos", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("External Proxy - GET /api/backend/videos", False, f"Exception: {str(e)}")
        
        # Test proxy SEO endpoint  
        try:
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos/{COMPLETED_VIDEO_ID}/seo", timeout=30)
            if response.status_code == 200:
                data = response.json()
                required_fields = ["viral_title", "description", "hashtags", "script"]
                if all(field in data for field in required_fields):
                    success_count += self.log_result(
                        "External Proxy - GET /api/backend/videos/{id}/seo", True,
                        "Successfully proxied SEO endpoint to FastAPI",
                        {
                            "viral_title": data.get("viral_title", "")[:30] + "...",
                            "hashtags_count": len(data.get("hashtags", []))
                        }
                    )
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_result("External Proxy - GET /api/backend/videos/{id}/seo", False, f"Missing fields: {missing}")
            else:
                self.log_result("External Proxy - GET /api/backend/videos/{id}/seo", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("External Proxy - GET /api/backend/videos/{id}/seo", False, f"Exception: {str(e)}")
        
        return success_count
    
    def run_all_tests(self):
        """Run comprehensive testing as per review request"""
        print("=" * 80)
        print("🚀 FOCUSED BACKEND API TESTING - REVIEW REQUEST VALIDATION")
        print("=" * 80)
        print(f"FastAPI: {FASTAPI_BASE_URL}")
        print(f"External: {EXTERNAL_BASE_URL}")  
        print(f"Target Video: {COMPLETED_VIDEO_ID}")
        print("=" * 80)
        
        total_success = 0
        
        # Basic endpoints (1-3)
        print("🔸 TESTING BASIC ENDPOINTS...")
        total_success += self.test_basic_endpoints()
        
        # Video generation (4)
        print("🔸 TESTING VIDEO GENERATION...")
        gen_success, test_video_id = self.test_generation_endpoint()
        total_success += gen_success
        
        # Delete workflow (5)
        print("🔸 TESTING DELETE WORKFLOW...")
        total_success += self.test_delete_workflow(test_video_id)
        
        # NEW SEO endpoints (6-8)
        print("🔸 TESTING NEW SEO ENDPOINTS...")
        total_success += self.test_new_seo_endpoints()
        
        # External proxy (9-10)
        print("🔸 TESTING EXTERNAL PROXY...")
        total_success += self.test_external_proxy()
        
        # Final summary
        print("=" * 80)
        print("📊 FINAL RESULTS")
        print("=" * 80)
        
        total_tests = len(self.results)
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {total_success}")
        print(f"❌ Failed: {total_tests - total_success}")
        print(f"📈 Success Rate: {(total_success/total_tests*100):.1f}%")
        
        print("\n📋 SUMMARY BY TEST:")
        for result in self.results:
            status = "✅" if result["success"] else "❌"
            print(f"   {status} {result['test']}")
        
        if total_tests - total_success > 0:
            print("\n🚨 FAILED TESTS:")
            for result in self.results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['message']}")
        
        print("=" * 80)
        if total_success == total_tests:
            print("🎉 ALL TESTS PASSED! All endpoints working correctly.")
        else:
            print(f"⚠️ {total_tests - total_success} test(s) failed.")
        print("=" * 80)

if __name__ == "__main__":
    tester = FocusedTester()
    tester.run_all_tests()