import os
import logging
import asyncio
from typing import Dict, List, Any
import fal_client
import httpx
import aiofiles
import time

logger = logging.getLogger(__name__)


class VisualGenerator:
    """Generate video clips using fal.ai Luma Dream Machine with production-grade retry logic."""
    
    def __init__(self):
        fal_key = os.getenv("FAL_KEY")
        if not fal_key:
            raise ValueError("FAL_KEY not found in environment")
        
        os.environ["FAL_KEY"] = fal_key
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Exponential backoff configuration
        self.max_retries = 3
        self.retry_delays = [5, 10, 20]  # seconds: 5s, 10s, 20s
        
        logger.info("✅ fal.ai client initialized with Exponential Backoff enabled")
    
    async def generate_clips(self, prompts: List[str], video_id: str) -> Dict[str, Any]:
        """
        Generate 2x 5-second video clips from text prompts using Luma Dream Machine.
        Implements Exponential Backoff and Graceful Degradation.
        """
        try:
            prompts_to_use = prompts[:2]
            logger.info(f"🎨 Generating {len(prompts_to_use)} video clips with Exponential Backoff...")
            
            clip_paths = []
            errors = []
            
            # Generate clips sequentially to reduce API load and improve reliability
            for idx, prompt in enumerate(prompts_to_use):
                result = await self._generate_clip_with_retry(prompt, video_id, idx)
                if result["success"]:
                    clip_paths.append(result["path"])
                else:
                    errors.append({
                        "clip_index": idx,
                        "error": result["error"],
                        "retries_attempted": result.get("retries", 0)
                    })
            
            # Graceful Degradation: Need at least 1 clip to proceed
            if len(clip_paths) < 1:
                error_summary = "; ".join([f"Clip {e['clip_index']}: {e['error']}" for e in errors])
                return {
                    "success": False,
                    "error": f"All video clips failed after retries. Errors: {error_summary}",
                    "error_details": {
                        "service": "fal.ai",
                        "step": "video_generation",
                        "clip_errors": errors
                    }
                }
            
            if len(clip_paths) < len(prompts_to_use):
                logger.warning(f"⚠️ Graceful Degradation: {len(clip_paths)}/{len(prompts_to_use)} clips succeeded. Proceeding with available clips.")
            
            logger.info(f"✅ Successfully generated {len(clip_paths)} out of {len(prompts_to_use)} clips")
            
            return {
                "success": True,
                "clip_paths": clip_paths,
                "partial_failure": len(clip_paths) < len(prompts_to_use),
                "errors": errors if errors else None
            }
            
        except Exception as e:
            logger.error(f"❌ Visual generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "error_details": {
                    "service": "fal.ai",
                    "step": "video_generation",
                    "message": str(e)
                }
            }
    
    async def _generate_clip_with_retry(
        self,
        prompt: str,
        video_id: str,
        index: int
    ) -> Dict[str, Any]:
        """
        Generate a single clip with Exponential Backoff retry logic.
        Retries: 5s -> 10s -> 20s
        """
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                if attempt > 0:
                    delay = self.retry_delays[min(attempt - 1, len(self.retry_delays) - 1)]
                    logger.info(f"🔄 Retry {attempt}/{self.max_retries - 1} for clip {index + 1} after {delay}s delay...")
                    await asyncio.sleep(delay)
                
                path = await self._generate_single_clip(prompt, video_id, index)
                return {"success": True, "path": path, "retries": attempt}
                
            except Exception as e:
                last_error = str(e)
                logger.warning(f"⚠️ Clip {index + 1} attempt {attempt + 1}/{self.max_retries} failed: {e}")
        
        logger.error(f"❌ Clip {index + 1} failed after {self.max_retries} attempts. Last error: {last_error}")
        return {
            "success": False,
            "error": f"Failed after {self.max_retries} retries: {last_error}",
            "retries": self.max_retries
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
            logger.info(f"🎬 Generating clip {index + 1}: {prompt[:80]}...")
            
            start_time = time.time()
            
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
            
            elapsed = time.time() - start_time
            
            video_url = result.get("video", {}).get("url")
            if not video_url:
                raise Exception(f"No video URL in result: {result}")
            
            logger.info(f"✅ Clip {index + 1} generated in {elapsed:.1f}s: {video_url}")
            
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
        """Download video from URL to local file with retry."""
        max_download_retries = 2
        
        for attempt in range(max_download_retries):
            try:
                async with httpx.AsyncClient(timeout=300.0) as client:
                    response = await client.get(url)
                    response.raise_for_status()
                    
                    async with aiofiles.open(output_path, 'wb') as f:
                        await f.write(response.content)
                    
                    logger.info(f"💾 Downloaded video: {output_path} ({len(response.content)} bytes)")
                    return
            except Exception as e:
                if attempt < max_download_retries - 1:
                    logger.warning(f"Download retry {attempt + 1}: {e}")
                    await asyncio.sleep(3)
                else:
                    logger.error(f"Failed to download video from {url}: {e}")
                    raise
