import os
import logging
import asyncio
from typing import Dict, List, Any
import httpx
import aiofiles
import time
import random

logger = logging.getLogger(__name__)


class VisualGenerator:
    """
    Zero-Cost Visual Engine with 3-Tier Fallback:
    
    Tier 1: Google Veo 3.0 video clips (free daily quota)
    Tier 2: Gemini 2.5 Flash image generation (free daily quota)
    Tier 3: Auto-generated cinematic gradient scenes (ALWAYS works, no API)
    
    Ken Burns effect is applied to all images/gradients in the assembler.
    Guarantees 6 unique visual assets regardless of API availability.
    """
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        self.api_key = api_key
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Initialize Google GenAI client
        try:
            from google import genai
            self.genai_client = genai.Client(api_key=api_key)
            self.genai_available = True
        except Exception as e:
            logger.warning(f"Google GenAI client init failed: {e}")
            self.genai_available = False
        
        # Config
        self.max_veo_clips = 2
        self.veo_timeout = 300
        self.rate_limit_delay = 35  # seconds between Gemini image requests
        
        # Pexels API for real stock images (Tier 3)
        self.pexels_key = os.getenv("PEXELS_API_KEY", "")
        if self.pexels_key:
            logger.info("✅ Pexels API key loaded for stock image fallback")
        
        logger.info("✅ Visual Engine initialized (Veo + Gemini Image + Pexels Fallback)")
    
    async def generate_clips(self, prompts: List[str], video_id: str) -> Dict[str, Any]:
        """
        Generate 6 unique visual assets using 3-tier fallback system.
        GUARANTEED to return at least 6 assets (uses gradient fallback).
        """
        try:
            prompts_to_use = prompts[:6]
            # Ensure exactly 6 prompts
            while len(prompts_to_use) < 6:
                prompts_to_use.append("Abstract cinematic scene related to industrial manufacturing")
            
            logger.info(f"🎨 Generating {len(prompts_to_use)} visual assets...")
            
            clip_paths = []
            errors = []
            
            # ── Tier 1: Try Veo for first 2 prompts ─────────────────────
            veo_quota_exhausted = False
            if self.genai_available:
                logger.info("📹 Tier 1: Attempting Veo video clips...")
                for idx in range(min(self.max_veo_clips, len(prompts_to_use))):
                    if veo_quota_exhausted:
                        break
                    try:
                        result = await self._generate_veo_clip(prompts_to_use[idx], video_id, idx)
                        if result["success"]:
                            clip_paths.append({"path": result["path"], "type": "video", "index": idx})
                            logger.info(f"  ✅ Veo clip {idx + 1} OK")
                        else:
                            errors.append({"tier": 1, "index": idx, "error": result["error"]})
                            logger.info(f"  ⚠️ Veo clip {idx + 1} failed: {result['error'][:80]}")
                            # Detect daily quota exhaustion - skip remaining Veo attempts
                            if "RESOURCE_EXHAUSTED" in result["error"] or "429" in result["error"]:
                                veo_quota_exhausted = True
                                logger.info("  ⏭️ Veo daily quota exhausted, skipping remaining")
                    except Exception as e:
                        errors.append({"tier": 1, "index": idx, "error": str(e)})
                        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                            veo_quota_exhausted = True
            
            # ── Tier 2: Gemini Image for remaining prompts ───────────────
            covered_indices = {c["index"] for c in clip_paths}
            remaining_indices = [i for i in range(len(prompts_to_use)) if i not in covered_indices]
            gemini_img_quota_exhausted = False
            
            if self.genai_available and remaining_indices:
                logger.info(f"🖼️ Tier 2: Attempting Gemini image generation for {len(remaining_indices)} scenes...")
                for idx in remaining_indices:
                    if gemini_img_quota_exhausted:
                        break
                    try:
                        result = await self._generate_gemini_image(prompts_to_use[idx], video_id, idx)
                        if result["success"]:
                            clip_paths.append({"path": result["path"], "type": "image", "index": idx})
                            logger.info(f"  ✅ Gemini image {idx + 1} OK")
                        else:
                            errors.append({"tier": 2, "index": idx, "error": result["error"]})
                            logger.info(f"  ⚠️ Gemini image {idx + 1} failed: {result['error'][:80]}")
                            # Detect daily quota exhaustion
                            if "PerDay" in result["error"] or "RESOURCE_EXHAUSTED" in result["error"]:
                                gemini_img_quota_exhausted = True
                                logger.info("  ⏭️ Gemini Image daily quota exhausted, skipping remaining")
                    except Exception as e:
                        errors.append({"tier": 2, "index": idx, "error": str(e)})
                        if "PerDay" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                            gemini_img_quota_exhausted = True
            
            # ── Tier 3: Pexels illustration images for remaining ────────
            covered_indices = {c["index"] for c in clip_paths}
            still_remaining = [i for i in range(len(prompts_to_use)) if i not in covered_indices]
            
            if still_remaining and self.pexels_key:
                logger.info(f"🖼️ Tier 3: Fetching {len(still_remaining)} Pexels illustration images...")
                for idx in still_remaining:
                    try:
                        result = await self._fetch_pexels_image(prompts_to_use[idx], video_id, idx)
                        if result["success"]:
                            clip_paths.append({"path": result["path"], "type": "image", "index": idx})
                            logger.info(f"  ✅ Pexels image {idx + 1} OK")
                    except Exception as e:
                        logger.warning(f"  ⚠️ Pexels {idx + 1} failed: {e}")
                        errors.append({"tier": 3, "index": idx, "error": str(e)})
            
            # ── Tier 4: Gradient fallback for ANY still remaining ──────────
            covered_indices = {c["index"] for c in clip_paths}
            still_remaining = [i for i in range(len(prompts_to_use)) if i not in covered_indices]
            
            if still_remaining:
                logger.info(f"🎨 Tier 4: Generating {len(still_remaining)} gradient scenes (zero-cost fallback)...")
                for idx in still_remaining:
                    try:
                        result = await self._generate_gradient_image(prompts_to_use[idx], video_id, idx)
                        if result["success"]:
                            clip_paths.append({"path": result["path"], "type": "image", "index": idx})
                            logger.info(f"  ✅ Gradient scene {idx + 1} OK")
                    except Exception as e:
                        logger.warning(f"  ⚠️ Gradient {idx + 1} failed: {e}")
            
            # Sort by index to maintain scene order
            clip_paths.sort(key=lambda x: x.get("index", 0))
            
            video_count = sum(1 for c in clip_paths if c["type"] == "video")
            image_count = sum(1 for c in clip_paths if c["type"] == "image")
            
            logger.info(f"✅ Generated {len(clip_paths)} assets: {video_count} videos + {image_count} images")
            
            if not clip_paths:
                return {
                    "success": False,
                    "error": "All visual generation tiers failed",
                    "error_details": {"service": "visual_engine", "errors": errors}
                }
            
            return {
                "success": True,
                "clip_paths": clip_paths,
                "partial_failure": len(clip_paths) < 6,
                "tiers_used": list(set(
                    (1 if c["type"] == "video" else 2) if any(
                        e.get("tier") != 3 for e in errors
                    ) else 3
                    for c in clip_paths
                )),
                "errors": errors if errors else None
            }
            
        except Exception as e:
            logger.error(f"❌ Visual generation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "error_details": {"service": "visual_engine", "message": str(e)}
            }
    
    async def _generate_veo_clip(self, prompt: str, video_id: str, index: int) -> Dict[str, Any]:
        """Tier 1: Generate video clip with Google Veo 3.0."""
        try:
            from google.genai import types
            
            start_time = time.time()
            
            operation = await asyncio.to_thread(
                self.genai_client.models.generate_videos,
                model="veo-3.0-generate-001",
                prompt=f"Cinematic 8-second video: {prompt}. Smooth camera, professional, no text, no faces.",
                config=types.GenerateVideosConfig(
                    aspect_ratio="9:16",
                    number_of_videos=1,
                ),
            )
            
            # Poll for completion
            elapsed = 0
            while not operation.done and elapsed < self.veo_timeout:
                await asyncio.sleep(15)
                elapsed += 15
                operation = await asyncio.to_thread(
                    self.genai_client.operations.get, operation
                )
            
            if not operation.done:
                return {"success": False, "error": f"Veo timeout ({self.veo_timeout}s)"}
            
            if not operation.response or not operation.response.generated_videos:
                return {"success": False, "error": "No video returned"}
            
            generated = operation.response.generated_videos[0]
            output_path = os.path.join(self.temp_dir, f"{video_id}_clip_{index}.mp4")
            
            await asyncio.to_thread(generated.video.save, output_path)
            
            elapsed_total = time.time() - start_time
            size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            logger.info(f"  Veo clip saved: {size / 1024:.0f}KB in {elapsed_total:.0f}s")
            
            return {"success": True, "path": output_path}
            
        except Exception as e:
            return {"success": False, "error": str(e)[:200]}
    
    async def _generate_gemini_image(self, prompt: str, video_id: str, index: int) -> Dict[str, Any]:
        """Tier 2: Generate image with Gemini 2.5 Flash Image model."""
        try:
            from google.genai import types
            
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    response = await asyncio.to_thread(
                        self.genai_client.models.generate_content,
                        model="gemini-2.5-flash-image",
                        contents=f"Generate a cinematic 9:16 vertical photograph: {prompt}. Professional photography, dramatic lighting, high quality, no text overlay, no watermarks, no human faces.",
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE", "TEXT"],
                        ),
                    )
                    
                    for part in response.candidates[0].content.parts:
                        if part.inline_data:
                            data = part.inline_data.data
                            mime = str(part.inline_data.mime_type)
                            ext = "png" if "png" in mime else "jpg"
                            output_path = os.path.join(self.temp_dir, f"{video_id}_img_{index}.{ext}")
                            
                            async with aiofiles.open(output_path, 'wb') as f:
                                await f.write(data)
                            
                            logger.info(f"  Gemini image saved: {len(data) / 1024:.0f}KB")
                            return {"success": True, "path": output_path}
                    
                    return {"success": False, "error": "No image in response"}
                    
                except Exception as retry_err:
                    error_str = str(retry_err)
                    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                        # Check if it's a daily limit (won't reset soon)
                        if "PerDay" in error_str:
                            return {"success": False, "error": error_str[:200]}
                        # Per-minute limit - retry after delay
                        if attempt < max_retries - 1:
                            wait_time = self.rate_limit_delay * (attempt + 1)
                            logger.info(f"  Rate limited, waiting {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            continue
                    return {"success": False, "error": str(retry_err)[:200]}
            
            return {"success": False, "error": "Max retries exceeded"}
            
        except Exception as e:
            return {"success": False, "error": str(e)[:200]}
    
    async def _generate_gradient_image(self, prompt: str, video_id: str, index: int) -> Dict[str, Any]:
        """
        Tier 3: Download a real stock photo from Pexels API.
        Searches for topic-relevant high-quality portrait images.
        Falls back to a simple gradient only if Pexels also fails.
        """
        try:
            if self.pexels_key:
                result = await self._fetch_pexels_image(prompt, video_id, index)
                if result["success"]:
                    return result
                logger.warning(f"  Pexels failed, falling back to gradient: {result.get('error', '')}")
            
            # Ultimate fallback: simple gradient
            return await self._generate_simple_gradient(video_id, index)
            
        except Exception as e:
            logger.error(f"  Tier 3 generation failed: {e}")
            return await self._generate_simple_gradient(video_id, index)
    
    async def _fetch_pexels_image(self, prompt: str, video_id: str, index: int) -> Dict[str, Any]:
        """Fetch a real stock photo from Pexels API."""
        try:
            # Extract key search terms from the visual prompt
            search_terms = prompt.lower()
            # Remove "Scene N:" prefix patterns
            import re
            search_terms = re.sub(r'scene\s*\d+\s*:?\s*', '', search_terms)
            search_terms = re.sub(r'\[.*?\]', '', search_terms)  # Remove brackets
            # Remove common style/prompt words to get the SUBJECT
            style_words = ['cinematic', 'dramatic', 'lighting', 'close-up', 'macro', 'aerial',
                         'slow motion', 'scene', 'showing', 'view', 'shot', 'professional',
                         'high quality', 'modern', 'ancient', 'visual', 'image', 'extreme',
                         'detailed', 'stunning', 'panoramic', 'time-lapse', 'hook', 'payoff',
                         'wide', 'dark', 'neon', 'blue', 'golden', 'warm', 'epic',
                         'futuristic', 'vintage', 'shallow depth', 'field', 'mysterious',
                         'mood', 'composition', 'setting', 'environment', 'sec',
                         '2d', 'animated', 'illustration', 'flat design', 'vibrant',
                         'colors', 'digital art', 'cartoon style', 'vector', 'isometric',
                         'bird\'s eye', 'side', 'cool', 'purple', 'tones', 'accents',
                         'palette', 'gradients', 'bright', 'educational', 'clean',
                         'cross-section', 'background', 'panoramic', 'colorful', 'orange']
            for word in style_words:
                search_terms = search_terms.replace(word, '')
            # Clean up and keep meaningful words
            words = [w.strip().strip(',') for w in search_terms.split() if len(w.strip().strip(',')) > 2]
            # Deduplicate while preserving order
            seen = set()
            unique_words = []
            for w in words:
                if w not in seen:
                    seen.add(w)
                    unique_words.append(w)
            search_terms = ' '.join(unique_words[:5])  # Keep top 5 meaningful words
            
            # Add "illustration" to bias toward illustrated content
            if search_terms.strip():
                search_terms = f"illustration {search_terms}".strip()
            
            if not search_terms.strip():
                search_terms = "industrial manufacturing"
            
            logger.info(f"  🔍 Pexels search: '{search_terms}'")
            
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    'https://api.pexels.com/v1/search',
                    params={
                        'query': search_terms,
                        'per_page': 6,
                        'orientation': 'portrait',
                        'size': 'large',
                    },
                    headers={'Authorization': self.pexels_key}
                )
                
                if resp.status_code != 200:
                    return {"success": False, "error": f"Pexels API error: {resp.status_code}"}
                
                data = resp.json()
                photos = data.get('photos', [])
                
                if not photos:
                    # Try a broader search
                    resp2 = await client.get(
                        'https://api.pexels.com/v1/search',
                        params={'query': search_terms.split()[0] if search_terms.split() else 'technology',
                                'per_page': 6, 'orientation': 'portrait'},
                        headers={'Authorization': self.pexels_key}
                    )
                    if resp2.status_code == 200:
                        photos = resp2.json().get('photos', [])
                
                if not photos:
                    return {"success": False, "error": "No Pexels images found"}
                
                # Pick a unique image (use index to avoid repetition)
                photo = photos[index % len(photos)]
                image_url = photo['src'].get('large2x') or photo['src'].get('large') or photo['src']['original']
                
                # Download the image
                img_resp = await client.get(image_url)
                if img_resp.status_code != 200:
                    return {"success": False, "error": f"Image download failed: {img_resp.status_code}"}
                
                output_path = os.path.join(self.temp_dir, f"{video_id}_pexels_{index}.jpg")
                async with aiofiles.open(output_path, 'wb') as f:
                    await f.write(img_resp.content)
                
                size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
                logger.info(f"  ✅ Pexels image: {size / 1024:.0f}KB from '{photo.get('photographer', 'unknown')}'")
                
                return {"success": True, "path": output_path}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _generate_simple_gradient(self, video_id: str, index: int) -> Dict[str, Any]:
        """Ultimate fallback: generate a simple gradient image."""
        try:
            from PIL import Image, ImageFilter
            import numpy as np
            
            width, height = 1080, 1920
            palettes = [
                [(20, 20, 40), (80, 40, 120)],
                [(10, 30, 50), (30, 100, 150)],
                [(40, 20, 10), (150, 80, 30)],
                [(10, 40, 30), (30, 120, 80)],
                [(50, 10, 30), (150, 40, 80)],
                [(15, 15, 35), (60, 60, 140)],
            ]
            color_top, color_bottom = palettes[index % len(palettes)]
            
            img_array = np.zeros((height, width, 3), dtype=np.uint8)
            for y in range(height):
                p = y / height
                s = p * p * (3 - 2 * p)
                img_array[y, :] = [
                    int(color_top[0] + (color_bottom[0] - color_top[0]) * s),
                    int(color_top[1] + (color_bottom[1] - color_top[1]) * s),
                    int(color_top[2] + (color_bottom[2] - color_top[2]) * s),
                ]
            
            noise = np.random.randint(-8, 8, img_array.shape, dtype=np.int16)
            img_array = np.clip(img_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            
            img = Image.fromarray(img_array).filter(ImageFilter.GaussianBlur(radius=2))
            output_path = os.path.join(self.temp_dir, f"{video_id}_grad_{index}.png")
            img.save(output_path, quality=95)
            
            return {"success": True, "path": output_path}
        except Exception as e:
            return {"success": False, "error": str(e)}
