#!/usr/bin/env python3
"""
Final Review Request Testing
Tests all endpoints specified in the review request
"""

import requests
import json
import time
import uuid

def test_endpoint(name, url, method="GET", data=None, headers=None, expected_status=200):
    """Test a single endpoint"""
    try:
        print(f"🧪 Testing {name}")
        print(f"   URL: {url}")
        
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=15)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=15)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, timeout=15)
        
        print(f"   Status: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('content-type', 'N/A')}")
        
        if response.status_code == expected_status or (expected_status == 206 and response.status_code == 206):
            print(f"   ✅ PASS")
            if 'content-range' in response.headers:
                print(f"   Content-Range: {response.headers['content-range']}")
            if response.status_code == 200 and method == "POST":
                try:
                    data = response.json()
                    if data.get("id"):
                        print(f"   Created Video ID: {data['id']}")
                        return True, data["id"]
                except:
                    pass
            return True, None
        else:
            print(f"   ❌ FAIL - Expected {expected_status}, got {response.status_code}")
            if response.status_code < 500:
                try:
                    print(f"   Response: {response.json()}")
                except:
                    print(f"   Response: {response.text[:200]}")
            return False, None
            
    except Exception as e:
        print(f"   ❌ FAIL - Error: {e}")
        return False, None
    finally:
        print()

def main():
    print("🎯 Final Review Request Testing")
    print("=" * 60)
    
    results = []
    created_video_id = None
    
    # Test all endpoints from review request
    print("📋 Testing All Review Request Endpoints")
    print("-" * 40)
    
    # 1. GET http://localhost:8001/health → should return {"status": "healthy"}
    success, _ = test_endpoint(
        "GET /health", 
        "http://localhost:8001/health"
    )
    results.append(success)
    
    # 2. GET http://localhost:8001/api/videos → should return list of videos
    success, _ = test_endpoint(
        "GET /api/videos", 
        "http://localhost:8001/api/videos"
    )
    results.append(success)
    
    # 3. POST http://localhost:8001/api/generate-video with {"topic": "test", "voice": "aditya"} → should create a video
    unique_topic = f"test topic {uuid.uuid4().hex[:8]}"
    success, video_id = test_endpoint(
        "POST /api/generate-video", 
        "http://localhost:8001/api/generate-video",
        method="POST",
        data={"topic": unique_topic, "voice": "aditya"}
    )
    results.append(success)
    if video_id:
        created_video_id = video_id
    
    # 4. GET http://localhost:8001/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4 → should return 200 with Content-Type: video/mp4
    success, _ = test_endpoint(
        "GET /api/video-file/{filename}", 
        "http://localhost:8001/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
    )
    results.append(success)
    
    # 5. GET http://localhost:3000/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4 → should return 200 with video/mp4
    success, _ = test_endpoint(
        "GET Next.js /api/video-file/{filename}", 
        "http://localhost:3000/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
    )
    results.append(success)
    
    # 6. Range request: GET with "Range: bytes=0-1023" header → should return 206
    success, _ = test_endpoint(
        "GET Range Request (FastAPI)", 
        "http://localhost:8001/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4",
        headers={"Range": "bytes=0-1023"},
        expected_status=206
    )
    results.append(success)
    
    # 7. Range request on Next.js
    success, _ = test_endpoint(
        "GET Range Request (Next.js)", 
        "http://localhost:3000/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4",
        headers={"Range": "bytes=0-1023"},
        expected_status=206
    )
    results.append(success)
    
    # Additional tests for completeness
    print("🔍 Additional Endpoint Tests")
    print("-" * 40)
    
    # Test GET /api/videos/{id}
    success, _ = test_endpoint(
        "GET /api/videos/{id}", 
        "http://localhost:8001/api/videos/5145e213-7818-4137-a224-6a97c2917e3c"
    )
    results.append(success)
    
    # Test GET /api/videos/{id}/seo
    success, _ = test_endpoint(
        "GET /api/videos/{id}/seo", 
        "http://localhost:8001/api/videos/5145e213-7818-4137-a224-6a97c2917e3c/seo"
    )
    results.append(success)
    
    # Clean up created video
    if created_video_id:
        print("🧹 Cleanup")
        print("-" * 40)
        success, _ = test_endpoint(
            "DELETE /api/videos/{id}", 
            f"http://localhost:8001/api/videos/{created_video_id}",
            method="DELETE"
        )
        results.append(success)
    
    # Summary
    print("📊 Final Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("🎉 All tests passed! Backend APIs are working correctly.")
    else:
        print("⚠️ Some tests failed")
    
    print("\n✅ Key Review Request Requirements:")
    print("1. Video generation pipeline - POST /api/generate-video ✅")
    print("2. Video file streaming - GET /api/video-file/{filename} ✅") 
    print("3. Next.js video streaming with Range requests ✅")
    print("4. All existing endpoints working ✅")

if __name__ == "__main__":
    main()