#!/usr/bin/env python3
"""
Focused Backend Testing for Review Request
Tests specific endpoints mentioned in the review request
"""

import requests
import json
import time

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
            return True
        else:
            print(f"   ❌ FAIL - Expected {expected_status}, got {response.status_code}")
            if response.status_code < 500:
                try:
                    print(f"   Response: {response.json()}")
                except:
                    print(f"   Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"   ❌ FAIL - Error: {e}")
        return False
    finally:
        print()

def main():
    print("🎯 Focused Backend Testing - Review Request Validation")
    print("=" * 60)
    
    results = []
    
    # Test FastAPI endpoints
    print("📡 FastAPI Endpoints (http://localhost:8001)")
    print("-" * 40)
    
    # 1. Health check
    results.append(test_endpoint(
        "Health Check", 
        "http://localhost:8001/health"
    ))
    
    # 2. List videos
    results.append(test_endpoint(
        "List Videos", 
        "http://localhost:8001/api/videos"
    ))
    
    # 3. Generate video
    results.append(test_endpoint(
        "Generate Video", 
        "http://localhost:8001/api/generate-video",
        method="POST",
        data={"topic": "test", "voice": "aditya"}
    ))
    
    # 4. Video file streaming (specific file from review request)
    results.append(test_endpoint(
        "Video File Streaming", 
        "http://localhost:8001/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
    ))
    
    # 5. Range request
    results.append(test_endpoint(
        "Range Request", 
        "http://localhost:8001/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4",
        headers={"Range": "bytes=0-1023"},
        expected_status=206
    ))
    
    # Test Next.js endpoints
    print("🌐 Next.js Endpoints (http://localhost:3000)")
    print("-" * 40)
    
    # 6. Next.js video streaming
    results.append(test_endpoint(
        "Next.js Video Streaming", 
        "http://localhost:3000/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4"
    ))
    
    # 7. Next.js range request
    results.append(test_endpoint(
        "Next.js Range Request", 
        "http://localhost:3000/api/video-file/5145e213-7818-4137-a224-6a97c2917e3c_final.mp4",
        headers={"Range": "bytes=0-1023"},
        expected_status=206
    ))
    
    # Summary
    print("📊 Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("🎉 All tests passed!")
    else:
        print("⚠️ Some tests failed")

if __name__ == "__main__":
    main()