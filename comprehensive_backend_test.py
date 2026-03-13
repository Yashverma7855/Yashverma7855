#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Hindi YouTube Shorts Generator
Tests all endpoints mentioned in the review request including NEW SEO endpoints
"""

import requests
import time
import json
from datetime import datetime
import os
import zipfile
import tempfile

# Test Configuration  
FASTAPI_BASE_URL = "http://localhost:8001"
EXTERNAL_BASE_URL = "https://hindi-content-studio-1.preview.emergentagent.com"

# Test video ID from review request
COMPLETED_VIDEO_ID = "f3be0dd2-7463-4359-affe-6d54f3b16dd6"

class ComprehensiveAPITester:
    def __init__(self):
        self.results = []
        self.video_ids = []
        self.test_video_id = None
        
    def log_result(self, test_name: str, success: bool, message: str, details: dict = None):
        """Log test result with timestamp"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        print(f"   {message}")
        if details:
            print(f"   Details: {json.dumps(details, indent=4)}")
        print()
        
        self.results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "details": details or {}
        })
    
    def test_health_endpoint(self):
        """1. GET /health - Should return {"status": "healthy"}"""
        try:
            print("🔍 Testing GET /health endpoint...")
            response = requests.get(f"{FASTAPI_BASE_URL}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy":
                    self.log_result(
                        "GET /health",
                        True,
                        'Correctly returned {"status": "healthy"}',
                        {"response": data}
                    )
                else:
                    self.log_result(
                        "GET /health",
                        False,
                        f"Wrong response format: {data}",
                        {"response": data}
                    )
            else:
                self.log_result(
                    "GET /health",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text}
                )
        except Exception as e:
            self.log_result("GET /health", False, f"Exception: {str(e)}")
    
    def test_list_videos(self):
        """2. GET /api/videos - Should return list of videos from Supabase"""
        try:
            print("🔍 Testing GET /api/videos endpoint...")
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos", timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    # Store video IDs for later tests
                    self.video_ids = [video.get("id") for video in data if video.get("id")]
                    
                    self.log_result(
                        "GET /api/videos",
                        True,
                        f"Successfully returned list of {len(data)} videos from Supabase PostgreSQL",
                        {"video_count": len(data), "collected_ids": len(self.video_ids)}
                    )
                else:
                    self.log_result(
                        "GET /api/videos",
                        False,
                        f"Response is not a list: {type(data).__name__}",
                        {"response": str(data)[:200]}
                    )
            else:
                self.log_result(
                    "GET /api/videos",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:300]}
                )
        except Exception as e:
            self.log_result("GET /api/videos", False, f"Exception: {str(e)}")
    
    def test_get_video_by_id(self):
        """3. GET /api/videos/{id} - Should return a single video"""
        if not self.video_ids:
            self.log_result("GET /api/videos/{id}", False, "No video IDs available")
            return
            
        try:
            print(f"🔍 Testing GET /api/videos/{{id}} endpoint...")
            video_id = self.video_ids[0]
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") == video_id:
                    self.log_result(
                        "GET /api/videos/{id}",
                        True,
                        f"Successfully returned single video {video_id}",
                        {"video_id": video_id, "topic": data.get("topic"), "status": data.get("status")}
                    )
                else:
                    self.log_result(
                        "GET /api/videos/{id}",
                        False,
                        f"ID mismatch: expected {video_id}, got {data.get('id')}",
                        {"expected": video_id, "actual": data.get("id")}
                    )
            else:
                self.log_result(
                    "GET /api/videos/{id}",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"video_id": video_id, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("GET /api/videos/{id}", False, f"Exception: {str(e)}")
    
    def test_generate_video_valid(self):
        """4. POST /api/generate-video - Should accept {"topic": "test clock history"} and start generation"""
        try:
            print("🔍 Testing POST /api/generate-video with 'test clock history'...")
            test_topic = "test clock history"
            payload = {"topic": test_topic}
            
            response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("topic") == test_topic and 
                    data.get("status") == "processing" and 
                    data.get("id")):
                    
                    # Store for potential cleanup
                    self.test_video_id = data.get("id")
                    self.video_ids.append(self.test_video_id)
                    
                    self.log_result(
                        "POST /api/generate-video",
                        True,
                        "Successfully accepted topic and started generation",
                        {
                            "generated_id": data.get("id"),
                            "topic": data.get("topic"),
                            "status": data.get("status")
                        }
                    )
                else:
                    self.log_result(
                        "POST /api/generate-video",
                        False,
                        "Response missing required fields or wrong values",
                        {"expected_topic": test_topic, "response": data}
                    )
            elif response.status_code == 409:
                self.log_result(
                    "POST /api/generate-video",
                    True,
                    "Duplicate topic correctly rejected (409 status)",
                    {"topic": test_topic}
                )
            else:
                self.log_result(
                    "POST /api/generate-video",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:300]}
                )
        except Exception as e:
            self.log_result("POST /api/generate-video", False, f"Exception: {str(e)}")
    
    def test_delete_video_workflow(self):
        """5. DELETE /api/videos/{id} - Create one via POST, then DELETE, verify 404"""
        try:
            print("🔍 Testing DELETE /api/videos/{{id}} workflow...")
            
            # Use the test video created in previous step
            if not self.test_video_id:
                print("   ⚠️ No test video available, creating one...")
                test_topic = f"Delete Test - {int(time.time())}"
                create_payload = {"topic": test_topic}
                create_response = requests.post(
                    f"{FASTAPI_BASE_URL}/api/generate-video",
                    json=create_payload,
                    timeout=15
                )
                
                if create_response.status_code == 200:
                    self.test_video_id = create_response.json().get("id")
                    print(f"   ✓ Created test video: {self.test_video_id}")
                    time.sleep(1)
            
            if self.test_video_id:
                print(f"   ✓ Using test video: {self.test_video_id}")
                
                # Delete the video
                delete_response = requests.delete(
                    f"{FASTAPI_BASE_URL}/api/videos/{self.test_video_id}",
                    timeout=10
                )
                
                if delete_response.status_code == 200:
                    print(f"   ✓ Delete request successful")
                    time.sleep(1)
                    
                    # Verify video is gone (should return 404)
                    verify_response = requests.get(
                        f"{FASTAPI_BASE_URL}/api/videos/{self.test_video_id}",
                        timeout=10
                    )
                    
                    if verify_response.status_code == 404:
                        self.log_result(
                            "DELETE /api/videos/{id} workflow",
                            True,
                            "Successfully completed: create → delete → verify 404",
                            {
                                "video_id": self.test_video_id,
                                "delete_response": delete_response.json(),
                                "verification_status": 404
                            }
                        )
                    else:
                        self.log_result(
                            "DELETE /api/videos/{id} workflow",
                            False,
                            f"Video still accessible after deletion (status: {verify_response.status_code})",
                            {"video_id": self.test_video_id, "verify_status": verify_response.status_code}
                        )
                else:
                    self.log_result(
                        "DELETE /api/videos/{id} workflow",
                        False,
                        f"Delete failed with status: {delete_response.status_code}",
                        {"video_id": self.test_video_id, "delete_status": delete_response.status_code}
                    )
            else:
                self.log_result(
                    "DELETE /api/videos/{id} workflow",
                    False,
                    "Could not create or find test video for deletion"
                )
        except Exception as e:
            self.log_result("DELETE /api/videos/{id} workflow", False, f"Exception: {str(e)}")
    
    def test_new_seo_endpoint(self):
        """6. NEW: GET /api/videos/{id}/seo - Use completed video ID. Should return JSON with viral_title, description, hashtags, script"""
        try:
            print(f"🔍 Testing NEW SEO endpoint with ID: {COMPLETED_VIDEO_ID}")
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/seo", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["viral_title", "description", "hashtags", "script"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields:
                    self.log_result(
                        "NEW: GET /api/videos/{id}/seo",
                        True,
                        f"Successfully returned SEO data with all required fields",
                        {
                            "video_id": COMPLETED_VIDEO_ID,
                            "viral_title": data.get("viral_title", "")[:50] + "...",
                            "hashtags_count": len(data.get("hashtags", [])),
                            "has_script": bool(data.get("script"))
                        }
                    )
                else:
                    self.log_result(
                        "NEW: GET /api/videos/{id}/seo",
                        False,
                        f"Missing required fields: {missing_fields}",
                        {"response": data}
                    )
            else:
                self.log_result(
                    "NEW: GET /api/videos/{id}/seo",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"video_id": COMPLETED_VIDEO_ID, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("NEW: GET /api/videos/{id}/seo", False, f"Exception: {str(e)}")
    
    def test_new_download_seo_endpoint(self):
        """7. NEW: GET /api/videos/{id}/download-seo - Should return ZIP file (application/zip, size > 1KB)"""
        try:
            print(f"🔍 Testing NEW SEO download endpoint with ID: {COMPLETED_VIDEO_ID}")
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/download-seo", timeout=20)
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '').lower()
                content_length = len(response.content)
                
                if 'application/zip' in content_type and content_length > 1024:
                    # Try to open the ZIP to verify it's valid
                    try:
                        with tempfile.NamedTemporaryFile(suffix='.zip') as temp_file:
                            temp_file.write(response.content)
                            temp_file.flush()
                            
                            with zipfile.ZipFile(temp_file.name, 'r') as zf:
                                file_list = zf.namelist()
                                
                                self.log_result(
                                    "NEW: GET /api/videos/{id}/download-seo",
                                    True,
                                    f"Successfully returned valid ZIP file ({content_length:,} bytes)",
                                    {
                                        "video_id": COMPLETED_VIDEO_ID,
                                        "content_type": content_type,
                                        "size_bytes": content_length,
                                        "zip_files": file_list
                                    }
                                )
                    except zipfile.BadZipFile:
                        self.log_result(
                            "NEW: GET /api/videos/{id}/download-seo",
                            False,
                            "Response claims to be ZIP but is not valid ZIP file",
                            {"content_type": content_type, "size_bytes": content_length}
                        )
                else:
                    self.log_result(
                        "NEW: GET /api/videos/{id}/download-seo",
                        False,
                        f"Wrong content type or size: {content_type}, {content_length} bytes",
                        {"content_type": content_type, "size_bytes": content_length}
                    )
            else:
                self.log_result(
                    "NEW: GET /api/videos/{id}/download-seo",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"video_id": COMPLETED_VIDEO_ID, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("NEW: GET /api/videos/{id}/download-seo", False, f"Exception: {str(e)}")
    
    def test_seo_nonexistent_id(self):
        """8. GET /api/videos/{id}/seo with nonexistent ID - Should return 404"""
        try:
            print("🔍 Testing SEO endpoint with nonexistent ID...")
            fake_id = "00000000-0000-0000-0000-000000000000"
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{fake_id}/seo", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "GET /api/videos/{nonexistent_id}/seo",
                    True,
                    "Correctly returned 404 for nonexistent video SEO",
                    {"test_id": fake_id}
                )
            else:
                self.log_result(
                    "GET /api/videos/{nonexistent_id}/seo",
                    False,
                    f"Expected 404, got {response.status_code}",
                    {"test_id": fake_id, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("GET /api/videos/{nonexistent_id}/seo", False, f"Exception: {str(e)}")
    
    def test_external_proxy_videos(self):
        """9. External proxy GET /api/backend/videos should work"""
        try:
            print("🔍 Testing External proxy - GET /api/backend/videos...")
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos", timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "External Proxy - GET /api/backend/videos",
                        True,
                        f"Successfully proxied to FastAPI, returned {len(data)} videos",
                        {"video_count": len(data)}
                    )
                else:
                    self.log_result(
                        "External Proxy - GET /api/backend/videos",
                        False,
                        f"Response not a list: {type(data).__name__}",
                        {"response": str(data)[:200]}
                    )
            else:
                self.log_result(
                    "External Proxy - GET /api/backend/videos",
                    False,
                    f"Proxy failed with status: {response.status_code}",
                    {"status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("External Proxy - GET /api/backend/videos", False, f"Exception: {str(e)}")
    
    def test_external_proxy_seo(self):
        """10. External proxy GET /api/backend/videos/{id}/seo should proxy to FastAPI"""
        try:
            print(f"🔍 Testing External proxy SEO with ID: {COMPLETED_VIDEO_ID}")
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos/{COMPLETED_VIDEO_ID}/seo", timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["viral_title", "description", "hashtags", "script"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields:
                    self.log_result(
                        "External Proxy - GET /api/backend/videos/{id}/seo",
                        True,
                        f"Successfully proxied SEO endpoint to FastAPI",
                        {
                            "video_id": COMPLETED_VIDEO_ID,
                            "viral_title": data.get("viral_title", "")[:50] + "...",
                            "hashtags_count": len(data.get("hashtags", []))
                        }
                    )
                else:
                    self.log_result(
                        "External Proxy - GET /api/backend/videos/{id}/seo",
                        False,
                        f"Missing required fields in proxied response: {missing_fields}",
                        {"response": data}
                    )
            else:
                self.log_result(
                    "External Proxy - GET /api/backend/videos/{id}/seo",
                    False,
                    f"Proxy failed with status: {response.status_code}",
                    {"video_id": COMPLETED_VIDEO_ID, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("External Proxy - GET /api/backend/videos/{id}/seo", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all comprehensive backend API tests as per review request"""
        print("=" * 80)
        print("🚀 Hindi YouTube Shorts Generator - COMPREHENSIVE BACKEND API TESTS")
        print("=" * 80)
        print("Testing all endpoints mentioned in the review request:")
        print("- FastAPI backend (http://localhost:8001)")
        print("- Next.js proxy routes (https://hindi-content-studio-1.preview.emergentagent.com)")
        print("- Database: Supabase (PostgreSQL)")
        print("- NEW SEO endpoints testing")
        print()
        
        # Core FastAPI tests per review request
        self.test_health_endpoint()
        self.test_list_videos()
        self.test_get_video_by_id()
        self.test_generate_video_valid()
        self.test_delete_video_workflow()
        
        # NEW SEO endpoints
        self.test_new_seo_endpoint()
        self.test_new_download_seo_endpoint()
        self.test_seo_nonexistent_id()
        
        # External proxy tests
        self.test_external_proxy_videos()
        self.test_external_proxy_seo()
        
        # Summary
        self.print_summary()
    
    def print_summary(self):
        """Print comprehensive test summary"""
        print("=" * 80)
        print("📊 COMPREHENSIVE TEST SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for result in self.results if result["success"])
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {total - passed}")
        print(f"📈 Success Rate: {(passed/total*100):.1f}%")
        print()
        
        if passed < total:
            print("🚨 FAILED TESTS:")
            for result in self.results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['message']}")
            print()
        
        print("📋 ALL RESULTS:")
        for result in self.results:
            status = "✅" if result["success"] else "❌"
            print(f"   {status} {result['test']}")
        
        print()
        print("=" * 80)
        if passed == total:
            print("🎉 ALL TESTS PASSED! Backend APIs are working correctly.")
        else:
            print("⚠️ Some tests failed. Review the details above.")
        print("=" * 80)
        
        return passed, total

if __name__ == "__main__":
    tester = ComprehensiveAPITester()
    tester.run_all_tests()