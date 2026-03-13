#!/usr/bin/env python3
"""
Focused Backend API Testing for Hindi YouTube Shorts Generator
Tests specific endpoints mentioned in the review request
"""

import requests
import time
import json
from datetime import datetime

# Test Configuration  
FASTAPI_BASE_URL = "http://localhost:8001"
EXTERNAL_BASE_URL = "https://hindi-content-studio-1.preview.emergentagent.com"

class FocusedAPITester:
    def __init__(self):
        self.results = []
        self.video_ids = []
        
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
                        f"Successfully returned list of {len(data)} videos from Supabase",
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
    
    def test_get_video_bad_id(self):
        """4. GET /api/videos/{bad_id} - Should return 404 for nonexistent ID"""
        try:
            print("🔍 Testing GET /api/videos/{{bad_id}} endpoint...")
            bad_id = "00000000-0000-0000-0000-000000000000"
            response = requests.get(f"{FASTAPI_BASE_URL}/api/videos/{bad_id}", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "GET /api/videos/{bad_id}",
                    True,
                    "Correctly returned 404 for nonexistent ID",
                    {"test_id": bad_id}
                )
            else:
                self.log_result(
                    "GET /api/videos/{bad_id}",
                    False,
                    f"Expected 404, got {response.status_code}",
                    {"test_id": bad_id, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("GET /api/videos/{bad_id}", False, f"Exception: {str(e)}")
    
    def test_generate_video_valid(self):
        """5. POST /api/generate-video - Should accept {"topic": "test"} and return new video record"""
        try:
            print("🔍 Testing POST /api/generate-video with valid topic...")
            test_topic = f"API Test Topic - {int(time.time())}"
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
                    self.video_ids.append(data.get("id"))
                    
                    self.log_result(
                        "POST /api/generate-video (valid)",
                        True,
                        "Successfully accepted topic and returned new video record with status='processing'",
                        {
                            "generated_id": data.get("id"),
                            "topic": data.get("topic"),
                            "status": data.get("status")
                        }
                    )
                else:
                    self.log_result(
                        "POST /api/generate-video (valid)",
                        False,
                        "Response missing required fields or wrong values",
                        {"expected_topic": test_topic, "response": data}
                    )
            elif response.status_code == 409:
                self.log_result(
                    "POST /api/generate-video (valid)",
                    True,
                    "Duplicate topic correctly rejected (409 status)",
                    {"topic": test_topic}
                )
            else:
                self.log_result(
                    "POST /api/generate-video (valid)",
                    False,
                    f"Wrong status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:300]}
                )
        except Exception as e:
            self.log_result("POST /api/generate-video (valid)", False, f"Exception: {str(e)}")
    
    def test_generate_video_missing_topic(self):
        """6. POST /api/generate-video - Should return 422 for missing topic field"""
        try:
            print("🔍 Testing POST /api/generate-video with missing topic...")
            payload = {}  # Missing topic field
            
            response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 422:
                self.log_result(
                    "POST /api/generate-video (missing topic)",
                    True,
                    "Correctly returned 422 for missing topic field",
                    {"status_code": response.status_code}
                )
            else:
                self.log_result(
                    "POST /api/generate-video (missing topic)",
                    False,
                    f"Expected 422, got {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:300]}
                )
        except Exception as e:
            self.log_result("POST /api/generate-video (missing topic)", False, f"Exception: {str(e)}")
    
    def test_delete_video_workflow(self):
        """7. DELETE /api/videos/{id} - Full delete workflow"""
        try:
            print("🔍 Testing DELETE /api/videos/{{id}} workflow...")
            
            # Step 1: Create a test video
            test_topic = f"Delete Test - {int(time.time())}"
            create_payload = {"topic": test_topic}
            create_response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=create_payload,
                timeout=15
            )
            
            if create_response.status_code == 200:
                video_id = create_response.json().get("id")
                if video_id:
                    print(f"   ✓ Created test video: {video_id}")
                    time.sleep(1)  # Wait for record creation
                    
                    # Step 2: Delete the video
                    delete_response = requests.delete(
                        f"{FASTAPI_BASE_URL}/api/videos/{video_id}",
                        timeout=10
                    )
                    
                    if delete_response.status_code == 200:
                        print(f"   ✓ Delete request successful")
                        time.sleep(1)  # Wait for deletion
                        
                        # Step 3: Verify video is gone
                        verify_response = requests.get(
                            f"{FASTAPI_BASE_URL}/api/videos/{video_id}",
                            timeout=10
                        )
                        
                        if verify_response.status_code == 404:
                            self.log_result(
                                "DELETE /api/videos/{id} workflow",
                                True,
                                "Successfully completed full delete workflow: create → delete → verify removal",
                                {
                                    "video_id": video_id,
                                    "delete_response": delete_response.json(),
                                    "verification_status": 404
                                }
                            )
                        else:
                            self.log_result(
                                "DELETE /api/videos/{id} workflow",
                                False,
                                f"Video still accessible after deletion (status: {verify_response.status_code})",
                                {"video_id": video_id, "verify_status": verify_response.status_code}
                            )
                    else:
                        self.log_result(
                            "DELETE /api/videos/{id} workflow",
                            False,
                            f"Delete failed with status: {delete_response.status_code}",
                            {"video_id": video_id, "delete_status": delete_response.status_code}
                        )
                else:
                    self.log_result(
                        "DELETE /api/videos/{id} workflow",
                        False,
                        "Failed to create test video (no ID returned)"
                    )
            else:
                self.log_result(
                    "DELETE /api/videos/{id} workflow",
                    False,
                    f"Failed to create test video (status: {create_response.status_code})"
                )
        except Exception as e:
            self.log_result("DELETE /api/videos/{id} workflow", False, f"Exception: {str(e)}")
    
    def test_delete_nonexistent(self):
        """8. DELETE /api/videos/{id} - Should return 404 for nonexistent video"""
        try:
            print("🔍 Testing DELETE with nonexistent ID...")
            fake_id = "00000000-0000-0000-0000-000000000000"
            response = requests.delete(f"{FASTAPI_BASE_URL}/api/videos/{fake_id}", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "DELETE /api/videos/{nonexistent_id}",
                    True,
                    "Correctly returned 404 for nonexistent video",
                    {"test_id": fake_id}
                )
            else:
                self.log_result(
                    "DELETE /api/videos/{nonexistent_id}",
                    False,
                    f"Expected 404, got {response.status_code}",
                    {"test_id": fake_id, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("DELETE /api/videos/{nonexistent_id}", False, f"Exception: {str(e)}")
    
    def test_external_proxy_list(self):
        """9. External Next.js proxy - GET /api/backend/videos"""
        try:
            print("🔍 Testing External Next.js proxy - GET /api/backend/videos...")
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos", timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "External Proxy - GET /api/backend/videos",
                        True,
                        f"Successfully proxied to FastAPI and returned {len(data)} videos",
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
    
    def test_external_proxy_by_id(self):
        """10. External Next.js proxy - GET /api/backend/videos/{id}"""
        if not self.video_ids:
            self.log_result("External Proxy - GET /api/backend/videos/{id}", False, "No video IDs available")
            return
            
        try:
            print("🔍 Testing External Next.js proxy - GET /api/backend/videos/{id}...")
            video_id = self.video_ids[0]
            response = requests.get(f"{EXTERNAL_BASE_URL}/api/backend/videos/{video_id}", timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") == video_id:
                    self.log_result(
                        "External Proxy - GET /api/backend/videos/{id}",
                        True,
                        f"Successfully proxied to FastAPI and returned video {video_id}",
                        {"video_id": video_id, "topic": data.get("topic")}
                    )
                else:
                    self.log_result(
                        "External Proxy - GET /api/backend/videos/{id}",
                        False,
                        f"ID mismatch: expected {video_id}, got {data.get('id')}",
                        {"expected": video_id, "actual": data.get("id")}
                    )
            else:
                self.log_result(
                    "External Proxy - GET /api/backend/videos/{id}",
                    False,
                    f"Proxy failed with status: {response.status_code}",
                    {"video_id": video_id, "status_code": response.status_code}
                )
        except Exception as e:
            self.log_result("External Proxy - GET /api/backend/videos/{id}", False, f"Exception: {str(e)}")
    
    def test_external_proxy_delete(self):
        """11. External Next.js proxy - DELETE /api/backend/videos/{id}"""
        try:
            print("🔍 Testing External Next.js proxy - DELETE /api/backend/videos/{id}...")
            
            # Create a test video first
            test_topic = f"External Proxy Delete Test - {int(time.time())}"
            create_payload = {"topic": test_topic}
            create_response = requests.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=create_payload,
                timeout=15
            )
            
            if create_response.status_code == 200:
                video_id = create_response.json().get("id")
                if video_id:
                    print(f"   ✓ Created test video for external delete: {video_id}")
                    time.sleep(1)
                    
                    # Delete via external proxy
                    delete_response = requests.delete(
                        f"{EXTERNAL_BASE_URL}/api/backend/videos/{video_id}",
                        timeout=20
                    )
                    
                    if delete_response.status_code == 200:
                        print(f"   ✓ External proxy delete successful")
                        time.sleep(1)
                        
                        # Verify deletion
                        verify_response = requests.get(
                            f"{FASTAPI_BASE_URL}/api/videos/{video_id}",
                            timeout=10
                        )
                        
                        if verify_response.status_code == 404:
                            self.log_result(
                                "External Proxy - DELETE /api/backend/videos/{id}",
                                True,
                                "Successfully deleted video via external proxy and verified removal",
                                {"video_id": video_id}
                            )
                        else:
                            self.log_result(
                                "External Proxy - DELETE /api/backend/videos/{id}",
                                False,
                                f"Video still accessible after proxy delete (status: {verify_response.status_code})",
                                {"video_id": video_id, "verify_status": verify_response.status_code}
                            )
                    else:
                        self.log_result(
                            "External Proxy - DELETE /api/backend/videos/{id}",
                            False,
                            f"External proxy delete failed: {delete_response.status_code}",
                            {"video_id": video_id, "delete_status": delete_response.status_code}
                        )
                else:
                    self.log_result(
                        "External Proxy - DELETE /api/backend/videos/{id}",
                        False,
                        "Failed to create test video for external delete"
                    )
            else:
                self.log_result(
                    "External Proxy - DELETE /api/backend/videos/{id}",
                    False,
                    f"Failed to create test video: {create_response.status_code}"
                )
        except Exception as e:
            self.log_result("External Proxy - DELETE /api/backend/videos/{id}", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all focused backend API tests as per review request"""
        print("=" * 80)
        print("🚀 Hindi YouTube Shorts Generator - FOCUSED BACKEND API TESTS")
        print("=" * 80)
        print("Testing all endpoints mentioned in the review request:")
        print("- FastAPI backend (http://localhost:8001)")
        print("- Next.js proxy routes (https://hindi-content-studio-1.preview.emergentagent.com)")
        print("- Database: Supabase (PostgreSQL)")
        print()
        
        # Core FastAPI tests
        self.test_health_endpoint()
        self.test_list_videos()
        self.test_get_video_by_id()
        self.test_get_video_bad_id()
        self.test_generate_video_valid()
        self.test_generate_video_missing_topic()
        self.test_delete_video_workflow()
        self.test_delete_nonexistent()
        
        # External proxy tests
        self.test_external_proxy_list()
        self.test_external_proxy_by_id()
        self.test_external_proxy_delete()
        
        # Summary
        self.print_summary()
    
    def print_summary(self):
        """Print comprehensive test summary"""
        print("=" * 80)
        print("📊 FOCUSED TEST SUMMARY")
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
        
        return passed, total

if __name__ == "__main__":
    tester = FocusedAPITester()
    tester.run_all_tests()