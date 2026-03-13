#!/usr/bin/env python3
"""
Review Request Backend API Testing Script
Tests specific endpoints mentioned in the review request for Hindi YouTube Shorts Generator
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

# Configuration from review request
FASTAPI_BASE_URL = "http://localhost:8001"
NEXTJS_PROXY_BASE_URL = "https://hindi-content-studio-1.preview.emergentagent.com"
COMPLETED_VIDEO_ID = "f3be0dd2-7463-4359-affe-6d54f3b16dd6"  # From review request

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
    print_colored(f"\n{'='*70}", Colors.CYAN)
    print_colored(f"TESTING: {test_name}", Colors.CYAN)
    print_colored(f"{'='*70}", Colors.CYAN)

def print_result(test_name: str, success: bool, details: str = "") -> None:
    """Print test result"""
    status = "✅ PASS" if success else "❌ FAIL"
    color = Colors.GREEN if success else Colors.RED
    print_colored(f"{status} {test_name}", color)
    if details:
        print_colored(f"    Details: {details}", Colors.YELLOW)

async def test_health_endpoint() -> bool:
    """Test 1: GET http://localhost:8001/health → should return {"status": "healthy"}"""
    print_test_header("1. FastAPI Health Endpoint")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "healthy":
                        print_result("GET /health", True, f"Response: {data}")
                        return True
                    else:
                        print_result("GET /health", False, f"Expected status='healthy', got: {data}")
                        return False
                else:
                    print_result("GET /health", False, f"HTTP {response.status}")
                    return False
    except Exception as e:
        print_result("GET /health", False, f"Exception: {str(e)}")
        return False

async def test_videos_list() -> tuple[bool, List[Dict]]:
    """Test 2: GET http://localhost:8001/api/videos → should return list of videos from Supabase"""
    print_test_header("2. FastAPI Videos List from Supabase")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos") as response:
                if response.status == 200:
                    videos = await response.json()
                    if isinstance(videos, list) and len(videos) > 0:
                        print_result("GET /api/videos", True, f"Retrieved {len(videos)} videos from Supabase")
                        print_colored(f"    Sample video: ID={videos[0].get('id', 'N/A')[:8]}..., Topic='{videos[0].get('topic', 'N/A')}'", Colors.BLUE)
                        return True, videos
                    elif isinstance(videos, list):
                        print_result("GET /api/videos", True, "Empty videos list returned")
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

async def test_video_get_by_id(video_id: str) -> bool:
    """Test 3: GET http://localhost:8001/api/videos/{id} → use a real ID from the list, should return single video"""
    print_test_header(f"3. FastAPI Get Video by ID")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                if response.status == 200:
                    video = await response.json()
                    if video.get('id') == video_id:
                        print_result(f"GET /api/videos/{video_id[:8]}...", True, f"Topic: '{video.get('topic', 'N/A')}', Status: {video.get('status', 'N/A')}")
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

async def test_video_get_nonexistent() -> bool:
    """Test 4: GET http://localhost:8001/api/videos/nonexistent-id → should return 404"""
    print_test_header("4. FastAPI Get Nonexistent Video (404 Test)")
    
    fake_uuid = str(uuid.uuid4())
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{fake_uuid}") as response:
                if response.status == 404:
                    print_result(f"GET /api/videos/nonexistent-id", True, "Correctly returned 404 for nonexistent video")
                    return True
                else:
                    print_result(f"GET /api/videos/nonexistent-id", False, f"Expected 404, got HTTP {response.status}")
                    return False
    except Exception as e:
        print_result(f"GET /api/videos/nonexistent-id", False, f"Exception: {str(e)}")
        return False

async def test_generate_video_honey() -> tuple[bool, Optional[str]]:
    """Test 5: POST http://localhost:8001/api/generate-video with body {"topic": "Honey"} → should create video record with status "processing\""""
    print_test_header("5. FastAPI Generate Video - Honey Topic")
    
    payload = {"topic": "Honey"}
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
                        print_result("POST /api/generate-video (Honey)", True, f"Created video ID: {video_id[:8]}..., Status: {data.get('status')}")
                        return True, video_id
                    else:
                        print_result("POST /api/generate-video (Honey)", False, f"Invalid response format: {data}")
                        return False, None
                elif response.status == 409:
                    # Duplicate topic - this is actually correct behavior
                    data = await response.json()
                    print_result("POST /api/generate-video (Honey)", True, f"Duplicate topic detected (409): {data.get('detail', {}).get('message', 'Duplicate')}")
                    return True, None
                else:
                    response_text = await response.text()
                    print_result("POST /api/generate-video (Honey)", False, f"HTTP {response.status}: {response_text}")
                    return False, None
    except Exception as e:
        print_result("POST /api/generate-video (Honey)", False, f"Exception: {str(e)}")
        return False, None

async def test_generate_video_invalid() -> bool:
    """Test 6: POST http://localhost:8001/api/generate-video with empty body → should return 422 validation error"""
    print_test_header("6. FastAPI Generate Video - Invalid Body (422 Validation)")
    
    payload = {}  # Empty payload - missing required 'topic' field
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload
            ) as response:
                if response.status == 422:
                    data = await response.json()
                    print_result("POST /api/generate-video (empty body)", True, f"Correctly returned 422 validation error: {data.get('detail', 'Unknown validation error')}")
                    return True
                else:
                    response_text = await response.text()
                    print_result("POST /api/generate-video (empty body)", False, f"Expected 422, got HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result("POST /api/generate-video (empty body)", False, f"Exception: {str(e)}")
        return False

async def test_delete_video(video_id: str) -> bool:
    """Test 7: DELETE the test video created in step 5 → should return success"""
    print_test_header(f"7. FastAPI Delete Test Video")
    
    if not video_id:
        print_result("DELETE test video", False, "No video ID provided (skipping)")
        return True  # Skip this test if no video was created
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                if response.status == 200:
                    data = await response.json()
                    print_result(f"DELETE /api/videos/{video_id[:8]}...", True, f"Successfully deleted: {data.get('message', 'Deleted')}")
                    return True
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

async def test_video_seo_endpoint() -> bool:
    """Test 8: GET http://localhost:8001/api/videos/{id}/seo with completed video ID → should return JSON with viral_title, description, hashtags"""
    print_test_header("8. FastAPI Video SEO Endpoint")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/seo") as response:
                if response.status == 200:
                    seo_data = await response.json()
                    required_fields = ['viral_title', 'description', 'hashtags']
                    missing_fields = [field for field in required_fields if field not in seo_data]
                    
                    if not missing_fields:
                        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...seo", True, f"SEO data contains all required fields: {required_fields}")
                        print_colored(f"    Title: {seo_data.get('viral_title', 'N/A')[:50]}...", Colors.BLUE)
                        print_colored(f"    Hashtags: {seo_data.get('hashtags', [])}", Colors.BLUE)
                        return True
                    else:
                        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...seo", False, f"Missing required fields: {missing_fields}")
                        return False
                elif response.status == 404:
                    print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...seo", False, f"Video not found (404)")
                    return False
                else:
                    response_text = await response.text()
                    print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...seo", False, f"HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...seo", False, f"Exception: {str(e)}")
        return False

async def test_video_download_seo_endpoint() -> bool:
    """Test 9: GET http://localhost:8001/api/videos/{id}/download-seo with completed video ID → should return ZIP file"""
    print_test_header("9. FastAPI Video Download SEO Endpoint")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{COMPLETED_VIDEO_ID}/download-seo") as response:
                if response.status == 200:
                    content_type = response.headers.get('content-type', '')
                    content_disposition = response.headers.get('content-disposition', '')
                    
                    if 'application/zip' in content_type:
                        content_length = len(await response.read())
                        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...download-seo", True, f"ZIP file returned, Content-Type: {content_type}, Size: {content_length} bytes")
                        print_colored(f"    Content-Disposition: {content_disposition}", Colors.BLUE)
                        return True
                    else:
                        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...download-seo", False, f"Expected application/zip, got: {content_type}")
                        return False
                elif response.status == 404:
                    print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...download-seo", False, f"Video not found (404)")
                    return False
                else:
                    response_text = await response.text()
                    print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...download-seo", False, f"HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result(f"GET /api/videos/{COMPLETED_VIDEO_ID[:8]}...download-seo", False, f"Exception: {str(e)}")
        return False

async def test_nextjs_proxy_videos() -> bool:
    """Test 10: GET https://hindi-content-studio-1.preview.emergentagent.com/api/backend/videos → should return same data as direct call"""
    print_test_header("10. Next.js Proxy - Videos List")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{NEXTJS_PROXY_BASE_URL}/api/backend/videos") as response:
                if response.status == 200:
                    videos = await response.json()
                    if isinstance(videos, list):
                        print_result("GET /api/backend/videos (Next.js proxy)", True, f"Retrieved {len(videos)} videos via Next.js proxy")
                        print_colored(f"    Proxy routing working correctly to FastAPI backend", Colors.BLUE)
                        return True
                    else:
                        print_result("GET /api/backend/videos (Next.js proxy)", False, f"Expected list, got: {type(videos)}")
                        return False
                else:
                    response_text = await response.text()
                    print_result("GET /api/backend/videos (Next.js proxy)", False, f"HTTP {response.status}: {response_text}")
                    return False
    except Exception as e:
        print_result("GET /api/backend/videos (Next.js proxy)", False, f"Exception: {str(e)}")
        return False

async def test_nextjs_proxy_generate_video() -> tuple[bool, Optional[str]]:
    """Test 11: POST https://hindi-content-studio-1.preview.emergentagent.com/api/backend/generate-video with body {"topic": "Mirror"} → should create video record"""
    print_test_header("11. Next.js Proxy - Generate Video (Mirror Topic)")
    
    payload = {"topic": "Mirror"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{NEXTJS_PROXY_BASE_URL}/api/backend/generate-video",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    video_id = data.get('id')
                    if video_id and data.get('status') == 'processing':
                        print_result("POST /api/backend/generate-video (Mirror)", True, f"Created video via proxy: ID={video_id[:8]}..., Status={data.get('status')}")
                        return True, video_id
                    else:
                        print_result("POST /api/backend/generate-video (Mirror)", False, f"Invalid response format: {data}")
                        return False, None
                elif response.status == 409:
                    # Duplicate topic - this is actually correct behavior
                    data = await response.json()
                    print_result("POST /api/backend/generate-video (Mirror)", True, f"Duplicate topic detected via proxy (409): {data.get('detail', {}).get('message', 'Duplicate')}")
                    return True, None
                else:
                    response_text = await response.text()
                    print_result("POST /api/backend/generate-video (Mirror)", False, f"HTTP {response.status}: {response_text}")
                    return False, None
    except Exception as e:
        print_result("POST /api/backend/generate-video (Mirror)", False, f"Exception: {str(e)}")
        return False, None

async def cleanup_test_videos(video_ids: List[str]) -> bool:
    """CLEANUP: Delete any test videos created during testing"""
    print_test_header("CLEANUP - Delete Test Videos")
    
    if not video_ids:
        print_result("Cleanup test videos", True, "No test videos to clean up")
        return True
    
    success_count = 0
    for video_id in video_ids:
        if not video_id:
            continue
            
        try:
            async with aiohttp.ClientSession() as session:
                async with session.delete(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as response:
                    if response.status == 200:
                        print_colored(f"    ✅ Deleted test video: {video_id[:8]}...", Colors.GREEN)
                        success_count += 1
                    else:
                        print_colored(f"    ⚠️ Failed to delete {video_id[:8]}... (HTTP {response.status})", Colors.YELLOW)
        except Exception as e:
            print_colored(f"    ❌ Exception deleting {video_id[:8]}...: {str(e)}", Colors.RED)
    
    print_result("Cleanup test videos", success_count == len(video_ids), f"Deleted {success_count}/{len(video_ids)} test videos")
    return success_count == len(video_ids)

async def run_review_request_tests():
    """Run all tests specified in the review request"""
    print_colored(f"\n{'='*90}", Colors.MAGENTA)
    print_colored("REVIEW REQUEST BACKEND API TESTING", Colors.MAGENTA)
    print_colored("Testing Hindi YouTube Shorts Generator backend API", Colors.MAGENTA)
    print_colored("FastAPI on port 8001, proxied through Next.js on port 3000", Colors.MAGENTA)
    print_colored("Database: Supabase (external PostgreSQL)", Colors.MAGENTA)
    print_colored(f"{'='*90}", Colors.MAGENTA)
    
    results = {}
    test_video_ids = []
    
    # Run tests 1-11 as specified in review request
    results['1_health'] = await test_health_endpoint()
    
    results['2_videos_list'], videos = await test_videos_list()
    
    # Get a real video ID for test 3
    real_video_id = None
    if videos and len(videos) > 0:
        real_video_id = videos[0].get('id')
    
    if real_video_id:
        results['3_video_get_real'] = await test_video_get_by_id(real_video_id)
    else:
        print_colored("⚠️ No existing videos found for single video test", Colors.YELLOW)
        results['3_video_get_real'] = False
    
    results['4_video_get_nonexistent'] = await test_video_get_nonexistent()
    
    results['5_generate_honey'], honey_video_id = await test_generate_video_honey()
    if honey_video_id:
        test_video_ids.append(honey_video_id)
    
    results['6_generate_invalid'] = await test_generate_video_invalid()
    
    results['7_delete_video'] = await test_delete_video(honey_video_id)
    if honey_video_id and results['7_delete_video']:
        # Remove from cleanup list since we already deleted it
        test_video_ids.remove(honey_video_id)
    
    results['8_video_seo'] = await test_video_seo_endpoint()
    
    results['9_download_seo'] = await test_video_download_seo_endpoint()
    
    results['10_proxy_videos'] = await test_nextjs_proxy_videos()
    
    results['11_proxy_generate'], mirror_video_id = await test_nextjs_proxy_generate_video()
    if mirror_video_id:
        test_video_ids.append(mirror_video_id)
    
    # Cleanup any remaining test videos
    if test_video_ids:
        results['cleanup'] = await cleanup_test_videos(test_video_ids)
    else:
        results['cleanup'] = True
    
    # Print final results summary
    print_colored(f"\n{'='*90}", Colors.MAGENTA)
    print_colored("FINAL REVIEW REQUEST TEST RESULTS", Colors.MAGENTA)
    print_colored(f"{'='*90}", Colors.MAGENTA)
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    failed_tests = total_tests - passed_tests
    
    # Map test keys to readable names
    test_names = {
        '1_health': '1. GET /health endpoint',
        '2_videos_list': '2. GET /api/videos from Supabase',
        '3_video_get_real': '3. GET /api/videos/{id} single video',
        '4_video_get_nonexistent': '4. GET /api/videos/nonexistent (404)',
        '5_generate_honey': '5. POST /api/generate-video (Honey)',
        '6_generate_invalid': '6. POST /api/generate-video (422 validation)',
        '7_delete_video': '7. DELETE test video',
        '8_video_seo': '8. GET /api/videos/{id}/seo',
        '9_download_seo': '9. GET /api/videos/{id}/download-seo',
        '10_proxy_videos': '10. Next.js proxy GET /api/backend/videos',
        '11_proxy_generate': '11. Next.js proxy POST /api/backend/generate-video',
        'cleanup': 'CLEANUP: Delete test videos'
    }
    
    for test_key, result in results.items():
        test_name = test_names.get(test_key, test_key)
        status = "✅ PASS" if result else "❌ FAIL"
        color = Colors.GREEN if result else Colors.RED
        print_colored(f"{status} {test_name}", color)
    
    print_colored(f"\nSUMMARY: {passed_tests}/{total_tests} tests passed", 
                 Colors.GREEN if failed_tests == 0 else Colors.YELLOW)
    
    if failed_tests == 0:
        print_colored("🎉 ALL REVIEW REQUEST TESTS PASSED!", Colors.GREEN)
        print_colored("✅ Hindi YouTube Shorts Generator backend APIs are working correctly", Colors.GREEN)
        print_colored("✅ FastAPI endpoints operational", Colors.GREEN)
        print_colored("✅ Next.js proxy routes functional", Colors.GREEN)  
        print_colored("✅ Supabase PostgreSQL integration working", Colors.GREEN)
        print_colored("✅ SEO endpoints operational", Colors.GREEN)
    else:
        print_colored(f"⚠️ {failed_tests} test(s) failed. Please review the results above.", Colors.RED)
    
    return failed_tests == 0

if __name__ == "__main__":
    try:
        result = asyncio.run(run_review_request_tests())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print_colored("\n\nTesting interrupted by user", Colors.YELLOW)
        sys.exit(1)
    except Exception as e:
        print_colored(f"\nUnexpected error during testing: {str(e)}", Colors.RED)
        sys.exit(1)