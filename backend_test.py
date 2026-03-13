#!/usr/bin/env python3
"""
Comprehensive Backend API Testing Script
Tests FastAPI backend at http://localhost:8001 and Next.js proxy routes
"""

import asyncio
import json
import sys
import os
from typing import Dict, List, Any, Optional
import uuid

try:
    import aiohttp
    import requests
except ImportError:
    print("Installing required packages...")
    os.system("pip install aiohttp requests")
    import aiohttp
    import requests

# Configuration
FASTAPI_BASE_URL = "http://localhost:8001"
NEXTJS_BASE_URL = "https://hindi-content-studio-1.preview.emergentagent.com"

# Color codes for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_colored(message: str, color: str = Colors.WHITE) -> None:
    """Print colored message"""
    print(f"{color}{message}{Colors.ENDC}")

def print_test_header(test_name: str) -> None:
    """Print test header"""
    print_colored(f"\n{'='*60}", Colors.CYAN)
    print_colored(f"TESTING: {test_name}", Colors.CYAN)
    print_colored(f"{'='*60}", Colors.CYAN)

def print_result(test_name: str, success: bool, details: str = "") -> None:
    """Print test result"""
    status = "✅ PASS" if success else "❌ FAIL"
    color = Colors.GREEN if success else Colors.RED
    print_colored(f"{status} {test_name}", color)
    if details:
        print_colored(f"    Details: {details}", Colors.YELLOW)

async def test_fastapi_health() -> bool:
    """Test FastAPI health endpoint"""
    print_test_header("FastAPI Health Check")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "healthy":
                        print_result("GET /health", True, f"Status: {data['status']}")
                        return True
                    else:
                        print_result("GET /health", False, f"Unexpected status: {data}")
                        return False
                else:
                    print_result("GET /health", False, f"HTTP {response.status}")
                    return False
    except Exception as e:
        print_result("GET /health", False, f"Exception: {str(e)}")
        return False

async def test_fastapi_videos_list() -> tuple[bool, List[Dict]]:
    """Test FastAPI list videos endpoint"""
    print_test_header("FastAPI Videos List")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos") as response:
                if response.status == 200:
                    videos = await response.json()
                    if isinstance(videos, list):
                        print_result("GET /api/videos", True, f"Retrieved {len(videos)} videos")
                        if videos:
                            print_colored(f"    Sample video ID: {videos[0].get('id', 'N/A')}", Colors.BLUE)
                            print_colored(f"    Sample video topic: {videos[0].get('topic', 'N/A')}", Colors.BLUE)
                        return True, videos
                    else:
                        print_result("GET /api/videos", False, f"Expected list, got: {type(videos)}")
                        return False, []
                else:
                    print_result("GET /api/videos", False, f"HTTP {response.status}")
                    return False, []
    except Exception as e:
        print_result("GET /api/videos", False, f"Exception: {str(e)}")
        return False, []

async def test_fastapi_video_get(video_id: str) -> bool:
    """Test FastAPI get single video endpoint"""
    print_test_header(f"FastAPI Get Video by ID")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                if response.status == 200:
                    video = await response.json()
                    if video.get('id') == video_id:
                        print_result(f"GET /api/videos/{video_id[:8]}...", True, f"Topic: {video.get('topic', 'N/A')}")
                        return True
                    else:
                        print_result(f"GET /api/videos/{video_id[:8]}...", False, f"ID mismatch")
                        return False
                elif response.status == 404:
                    print_result(f"GET /api/videos/{video_id[:8]}...", False, f"Video not found (404)")
                    return False
                else:
                    print_result(f"GET /api/videos/{video_id[:8]}...", False, f"HTTP {response.status}")
                    return False
    except Exception as e:
        print_result(f"GET /api/videos/{video_id[:8]}...", False, f"Exception: {str(e)}")
        return False

async def test_fastapi_video_get_nonexistent() -> bool:
    """Test FastAPI get nonexistent video endpoint"""
    print_test_header("FastAPI Get Nonexistent Video")
    
    fake_uuid = str(uuid.uuid4())
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{fake_uuid}") as response:
                if response.status == 404:
                    print_result(f"GET /api/videos/{fake_uuid[:8]}... (nonexistent)", True, "Correctly returned 404")
                    return True
                else:
                    print_result(f"GET /api/videos/{fake_uuid[:8]}... (nonexistent)", False, f"Expected 404, got HTTP {response.status}")
                    return False
    except Exception as e:
        print_result(f"GET /api/videos/{fake_uuid[:8]}... (nonexistent)", False, f"Exception: {str(e)}")
        return False

async def test_fastapi_generate_video_valid() -> tuple[bool, Optional[str]]:
    """Test FastAPI generate video with valid payload"""
    print_test_header("FastAPI Generate Video (Valid)")
    
    payload = {"topic": "test rubber stamp"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    video_id = data.get('id')
                    if video_id and data.get('status') == 'processing':
                        print_result("POST /api/generate-video (valid)", True, f"Created video ID: {video_id[:8]}...")
                        return True, video_id
                    else:
                        print_result("POST /api/generate-video (valid)", False, f"Invalid response format: {data}")
                        return False, None
                else:
                    response_text = await response.text()
                    print_result("POST /api/generate-video (valid)", False, f"HTTP {response.status}: {response_text}")
                    return False, None
    except Exception as e:
        print_result("POST /api/generate-video (valid)", False, f"Exception: {str(e)}")
        return False, None

async def test_fastapi_generate_video_invalid() -> bool:
    """Test FastAPI generate video with invalid payload"""
    print_test_header("FastAPI Generate Video (Invalid)")
    
    payload = {}  # Empty payload - missing required 'topic' field
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload
            ) as response:
                if response.status == 422:
                    print_result("POST /api/generate-video (invalid)", True, "Correctly returned 422 for missing topic")
                    return True
                else:
                    response_text = await response.text()
                    print_result("POST /api/generate-video (invalid)", False, f"Expected 422, got HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result("POST /api/generate-video (invalid)", False, f"Exception: {str(e)}")
        return False

async def test_fastapi_delete_video(video_id: str) -> bool:
    """Test FastAPI delete video endpoint"""
    print_test_header(f"FastAPI Delete Video")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('video_id') == video_id:
                        print_result(f"DELETE /api/videos/{video_id[:8]}...", True, f"Successfully deleted")
                        return True
                    else:
                        print_result(f"DELETE /api/videos/{video_id[:8]}...", False, f"Unexpected response: {data}")
                        return False
                elif response.status == 404:
                    print_result(f"DELETE /api/videos/{video_id[:8]}...", False, f"Video not found (404)")
                    return False
                else:
                    response_text = await response.text()
                    print_result(f"DELETE /api/videos/{video_id[:8]}...", False, f"HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result(f"DELETE /api/videos/{video_id[:8]}...", False, f"Exception: {str(e)}")
        return False

async def test_fastapi_delete_nonexistent() -> bool:
    """Test FastAPI delete nonexistent video"""
    print_test_header("FastAPI Delete Nonexistent Video")
    
    fake_uuid = str(uuid.uuid4())
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(f"{FASTAPI_BASE_URL}/api/videos/{fake_uuid}") as response:
                if response.status == 404:
                    print_result(f"DELETE /api/videos/{fake_uuid[:8]}... (nonexistent)", True, "Correctly returned 404")
                    return True
                else:
                    response_text = await response.text()
                    print_result(f"DELETE /api/videos/{fake_uuid[:8]}... (nonexistent)", False, f"Expected 404, got HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result(f"DELETE /api/videos/{fake_uuid[:8]}... (nonexistent)", False, f"Exception: {str(e)}")
        return False

async def test_nextjs_proxy_videos() -> tuple[bool, List[Dict]]:
    """Test Next.js proxy to FastAPI videos list"""
    print_test_header("Next.js Proxy - Videos List")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{NEXTJS_BASE_URL}/api/backend/videos") as response:
                if response.status == 200:
                    videos = await response.json()
                    if isinstance(videos, list):
                        print_result("GET /api/backend/videos (proxy)", True, f"Retrieved {len(videos)} videos via proxy")
                        return True, videos
                    else:
                        print_result("GET /api/backend/videos (proxy)", False, f"Expected list, got: {type(videos)}")
                        return False, []
                else:
                    response_text = await response.text()
                    print_result("GET /api/backend/videos (proxy)", False, f"HTTP {response.status}: {response_text}")
                    return False, []
    except Exception as e:
        print_result("GET /api/backend/videos (proxy)", False, f"Exception: {str(e)}")
        return False, []

async def test_nextjs_proxy_video_get(video_id: str) -> bool:
    """Test Next.js proxy to FastAPI get single video"""
    print_test_header("Next.js Proxy - Get Video by ID")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{NEXTJS_BASE_URL}/api/backend/videos/{video_id}") as response:
                if response.status == 200:
                    video = await response.json()
                    if video.get('id') == video_id:
                        print_result(f"GET /api/backend/videos/{video_id[:8]}... (proxy)", True, f"Topic: {video.get('topic', 'N/A')}")
                        return True
                    else:
                        print_result(f"GET /api/backend/videos/{video_id[:8]}... (proxy)", False, f"ID mismatch")
                        return False
                else:
                    response_text = await response.text()
                    print_result(f"GET /api/backend/videos/{video_id[:8]}... (proxy)", False, f"HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result(f"GET /api/backend/videos/{video_id[:8]}... (proxy)", False, f"Exception: {str(e)}")
        return False

async def test_create_delete_verify_workflow() -> bool:
    """Test complete create -> delete -> verify workflow"""
    print_test_header("Complete Create -> Delete -> Verify Workflow")
    
    print_colored("Step 1: Create a test video...", Colors.YELLOW)
    success, video_id = await test_fastapi_generate_video_valid()
    if not success or not video_id:
        print_result("Create->Delete->Verify workflow", False, "Failed to create test video")
        return False
    
    print_colored("Step 2: Delete the test video...", Colors.YELLOW)
    success = await test_fastapi_delete_video(video_id)
    if not success:
        print_result("Create->Delete->Verify workflow", False, "Failed to delete test video")
        return False
    
    print_colored("Step 3: Verify video is deleted...", Colors.YELLOW)
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                if response.status == 404:
                    print_result("Create->Delete->Verify workflow", True, "Video successfully deleted and verified")
                    return True
                else:
                    print_result("Create->Delete->Verify workflow", False, f"Video still exists after deletion (HTTP {response.status})")
                    return False
    except Exception as e:
        print_result("Create->Delete->Verify workflow", False, f"Exception during verification: {str(e)}")
        return False

async def run_all_tests():
    """Run all backend API tests"""
    print_colored(f"\n{'='*80}", Colors.MAGENTA)
    print_colored("COMPREHENSIVE BACKEND API TESTING", Colors.MAGENTA)
    print_colored("Testing FastAPI backend and Next.js proxy routes", Colors.MAGENTA)
    print_colored(f"{'='*80}", Colors.MAGENTA)
    
    results = {}
    
    # Test FastAPI direct endpoints
    results['health'] = await test_fastapi_health()
    
    results['videos_list'], videos = await test_fastapi_videos_list()
    
    # Get a real video ID for single video tests
    real_video_id = None
    if videos and len(videos) > 0:
        real_video_id = videos[0].get('id')
    
    if real_video_id:
        results['video_get_real'] = await test_fastapi_video_get(real_video_id)
    else:
        print_colored("⚠️ No existing videos found for single video test", Colors.YELLOW)
        results['video_get_real'] = False
    
    results['video_get_nonexistent'] = await test_fastapi_video_get_nonexistent()
    
    results['generate_video_valid'] = await test_fastapi_generate_video_valid()
    results['generate_video_invalid'] = await test_fastapi_generate_video_invalid()
    
    results['delete_nonexistent'] = await test_fastapi_delete_nonexistent()
    
    # Test complete create->delete->verify workflow
    results['create_delete_verify'] = await test_create_delete_verify_workflow()
    
    # Test Next.js proxy routes
    results['proxy_videos'], proxy_videos = await test_nextjs_proxy_videos()
    
    if proxy_videos and len(proxy_videos) > 0:
        proxy_video_id = proxy_videos[0].get('id')
        if proxy_video_id:
            results['proxy_video_get'] = await test_nextjs_proxy_video_get(proxy_video_id)
        else:
            results['proxy_video_get'] = False
    else:
        results['proxy_video_get'] = False
    
    # Print final results summary
    print_colored(f"\n{'='*80}", Colors.MAGENTA)
    print_colored("FINAL TEST RESULTS SUMMARY", Colors.MAGENTA)
    print_colored(f"{'='*80}", Colors.MAGENTA)
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    failed_tests = total_tests - passed_tests
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        color = Colors.GREEN if result else Colors.RED
        print_colored(f"{status} {test_name.replace('_', ' ').title()}", color)
    
    print_colored(f"\nSUMMARY: {passed_tests}/{total_tests} tests passed", 
                 Colors.GREEN if failed_tests == 0 else Colors.YELLOW)
    
    if failed_tests == 0:
        print_colored("🎉 ALL TESTS PASSED! Backend APIs are working correctly.", Colors.GREEN)
    else:
        print_colored(f"⚠️ {failed_tests} test(s) failed. Please review the results above.", Colors.RED)
    
    return failed_tests == 0

if __name__ == "__main__":
    try:
        result = asyncio.run(run_all_tests())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print_colored("\n\nTesting interrupted by user", Colors.YELLOW)
        sys.exit(1)
    except Exception as e:
        print_colored(f"\nUnexpected error during testing: {str(e)}", Colors.RED)
        sys.exit(1)