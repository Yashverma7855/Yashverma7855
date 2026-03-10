import os
import logging
import asyncio
from typing import Dict, List, Any
import fal_client
import httpx
import aiofiles

logger = logging.getLogger(__name__)


class VisualGenerator:
    """Generate video clips using fal.ai Luma Dream Machine."""
    
    def __init__(self):
        fal_key = os.getenv("FAL_KEY")
        if not fal_key:
            raise ValueError("FAL_KEY not found in environment")
        
        os.environ["FAL_KEY"] = fal_key
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ fal.ai client initialized")
    
    async def generate_clips(self, prompts: List[str], video_id: str) -> Dict[str, Any]:
        """
        Generate 6x 5-second video clips from text prompts using Luma Dream Machine.
        
        This is async and may take several minutes per clip.
        """
        try:
            logger.info(f"🎨 Generating {len(prompts)} video clips...")
            
            # Generate all clips concurrently (but Luma will queue them)
            tasks = [
                self._generate_single_clip(prompt, video_id, idx)
                for idx, prompt in enumerate(prompts[:6])
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Check for errors
            clip_paths = []
            for idx, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Clip {idx} failed: {result}")
                    return {
                        "success": False,
                        "error": f"Clip {idx} generation failed: {str(result)}"
                    }
                clip_paths.append(result)
            
            logger.info(f"✅ All {len(clip_paths)} clips generated successfully")
            
            return {
                "success": True,
                "clip_paths": clip_paths
            }
            
        except Exception as e:
            logger.error(f"❌ Visual generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _generate_single_clip(
        self,
        prompt: str,
        video_id: str,
        index: int
    ) -> str:
        """
        Generate a single 5-second video clip.
        """
        try:
            logger.info(f"🎬 Generating clip {index + 1}: {prompt[:50]}...")
            
            # Submit to fal.ai Luma Dream Machine Ray 2 (updated endpoint)
            # Using text-to-video endpoint
            result = await asyncio.to_thread(
                fal_client.subscribe,
                "fal-ai/luma-dream-machine/ray-2",
                arguments={
                    "prompt": f"Cinematic 5-second video: {prompt}. Professional industrial cinematography, high quality, smooth motion.",
                    "mode": "flex_1"
                },
                with_logs=True,
                on_queue_update=lambda update: self._log_queue_update(update, index)
            )
            
            # Get video URL from result
            video_url = result.get("video", {}).get("url")
            if not video_url:
                raise Exception(f"No video URL in result: {result}")
            
            logger.info(f"✅ Clip {index + 1} generated: {video_url}")
            
            # Download the video
            output_path = os.path.join(self.temp_dir, f"{video_id}_clip_{index}.mp4")
            await self._download_video(video_url, output_path)
            
            logger.info(f"✅ Clip {index + 1} downloaded: {output_path}")
            
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Clip {index + 1} generation failed: {e}")
            raise
    
    def _log_queue_update(self, update, index: int):
        """Log queue updates from fal.ai."""
        if isinstance(update, fal_client.InProgress):
            for log in update.logs:
                logger.info(f"Clip {index + 1}: {log.get('message', '')}")
    
    async def _download_video(self, url: str, output_path: str) -> None:
        """Download video from URL to local file."""
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                
                async with aiofiles.open(output_path, 'wb') as f:
                    await f.write(response.content)
                
                logger.info(f"💾 Downloaded video: {output_path} ({len(response.content)} bytes)")
        except Exception as e:
            logger.error(f"Failed to download video from {url}: {e}")
            raise