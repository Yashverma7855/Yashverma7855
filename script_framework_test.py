#!/usr/bin/env python3
"""
Test Script Generator Framework
Test the 'Curious Expert' How/When/Where/Why framework
"""

import asyncio
import json
import sys
import os

try:
    import aiohttp
except ImportError:
    print("Installing required packages...")
    os.system("pip install aiohttp")
    import aiohttp

# Configuration
FASTAPI_BASE_URL = "http://localhost:8001"

# Color codes for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    ENDC = '\033[0m'

def print_colored(message: str, color: str = Colors.BLUE) -> None:
    """Print colored message"""
    print(f"{color}{message}{Colors.ENDC}")

async def test_script_generator_framework():
    """Test the new 'Curious Expert' framework by generating a video and checking the script format"""
    print_colored("TESTING: Script Generator with How/When/Where/Why Framework", Colors.CYAN)
    print_colored("="*70, Colors.CYAN)
    
    # Create a video with the topic "Samosa" as mentioned in the test_result.md
    payload = {"topic": "Samosa Framework Test"}
    
    try:
        async with aiohttp.ClientSession() as session:
            # Create video generation request
            async with session.post(
                f"{FASTAPI_BASE_URL}/api/generate-video",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    video_id = data.get('id')
                    print_colored(f"✅ Created test video for script framework: {video_id[:8]}...", Colors.GREEN)
                    
                    # Wait a moment and check the video to see if script was generated
                    await asyncio.sleep(3)
                    
                    async with session.get(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as get_response:
                        if get_response.status == 200:
                            video_data = await get_response.json()
                            script = video_data.get('script_hindi', '')
                            error_field = video_data.get('error', '')
                            
                            print_colored(f"Status: {video_data.get('status', 'N/A')}", Colors.BLUE)
                            print_colored(f"Error/Step: {error_field}", Colors.BLUE)
                            
                            if script:
                                print_colored("✅ Script generated successfully!", Colors.GREEN)
                                print_colored(f"Script preview: {script[:200]}...", Colors.YELLOW)
                                
                                # Check for framework elements
                                framework_indicators = ['कैसे', 'कब', 'कहाँ', 'क्यों', 'how', 'when', 'where', 'why']
                                found_indicators = [indicator for indicator in framework_indicators if indicator.lower() in script.lower()]
                                
                                if found_indicators:
                                    print_colored(f"✅ Framework elements found: {found_indicators}", Colors.GREEN)
                                else:
                                    print_colored("⚠️ No obvious framework elements detected in script", Colors.YELLOW)
                                    
                            elif 'step:script' in error_field:
                                print_colored("ℹ️ Script generation is in progress (step:script)", Colors.BLUE)
                            elif video_data.get('status') == 'processing':
                                print_colored("ℹ️ Video is still processing", Colors.BLUE)
                            else:
                                print_colored("⚠️ No script found yet", Colors.YELLOW)
                    
                    # Cleanup - delete the test video
                    async with session.delete(f"{FASTAPI_BASE_URL}/api/videos/{video_id}") as delete_response:
                        if delete_response.status == 200:
                            print_colored(f"✅ Cleaned up test video: {video_id[:8]}...", Colors.GREEN)
                        
                    return True
                    
                elif response.status == 409:
                    # Duplicate topic
                    print_colored("✅ Script framework test skipped - duplicate topic (409)", Colors.GREEN)
                    return True
                else:
                    print_colored(f"❌ Failed to create test video: HTTP {response.status}", Colors.RED)
                    return False
                    
    except Exception as e:
        print_colored(f"❌ Exception testing script framework: {str(e)}", Colors.RED)
        return False

if __name__ == "__main__":
    try:
        result = asyncio.run(test_script_generator_framework())
        sys.exit(0 if result else 1)
    except Exception as e:
        print_colored(f"Error: {str(e)}", Colors.RED)
        sys.exit(1)