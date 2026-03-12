import os
import logging
import asyncio
from typing import Dict, List, Any
import httpx
import aiofiles
import time
import random
import math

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
        
        # Color palettes for gradient fallback (cinematic tones)
        self.color_palettes = [
            [(20, 20, 40), (80, 40, 120)],      # Deep purple
            [(10, 30, 50), (30, 100, 150)],      # Ocean blue
            [(40, 20, 10), (150, 80, 30)],       # Warm amber
            [(10, 40, 30), (30, 120, 80)],       # Forest green
            [(50, 10, 30), (150, 40, 80)],       # Crimson
            [(15, 15, 35), (60, 60, 140)],       # Midnight indigo
            [(40, 30, 10), (180, 140, 60)],      # Golden hour
            [(20, 30, 40), (70, 110, 150)],      # Steel blue
        ]
        
        logger.info("✅ Visual Engine initialized (Veo + Gemini Image + Gradient Fallback)")
    
    async def generate_clips(self, prompts: List[str], video_id: str) -> Dict[str, Any]:
        """
        Generate 6 unique visual assets using 3-tier fallback system.
        GUARANTEED to return at least 6 assets (uses gradient fallback).
        """
        try:
            prompts_to_use = prompts[:6]
            # Ensure exactly 6 prompts
            while len(prompts_to_use) < 6:
                prompts_to_use.append(f"Abstract cinematic scene related to industrial manufacturing")
            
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
            
            # ── Tier 3: Gradient fallback for ANY remaining ──────────────
            covered_indices = {c["index"] for c in clip_paths}
            still_remaining = [i for i in range(len(prompts_to_use)) if i not in covered_indices]
            
            if still_remaining:
                logger.info(f"🎨 Tier 3: Generating {len(still_remaining)} gradient scenes (zero-cost fallback)...")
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
        Tier 3: Generate a cinematic gradient image locally (ZERO API cost).
        Creates a beautiful vertical gradient with subtle noise for texture.
        """
        try:
            from PIL import Image, ImageDraw, ImageFilter
            import numpy as np
            
            width, height = 1080, 1920
            
            # Pick a unique color palette for this scene
            palette_idx = index % len(self.color_palettes)
            color_top, color_bottom = self.color_palettes[palette_idx]
            
            # Create gradient image
            img_array = np.zeros((height, width, 3), dtype=np.uint8)
            
            for y in range(height):
                progress = y / height
                # Smooth S-curve for more cinematic look
                smooth = progress * progress * (3 - 2 * progress)
                
                r = int(color_top[0] + (color_bottom[0] - color_top[0]) * smooth)
                g = int(color_top[1] + (color_bottom[1] - color_top[1]) * smooth)
                b = int(color_top[2] + (color_bottom[2] - color_top[2]) * smooth)
                
                img_array[y, :] = [r, g, b]
            
            # Add subtle noise for texture (cinematic film grain effect)
            noise = np.random.randint(-8, 8, img_array.shape, dtype=np.int16)
            img_array = np.clip(img_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            
            # Add a subtle vignette effect
            center_x, center_y = width // 2, height // 2
            max_dist = math.sqrt(center_x**2 + center_y**2)
            
            for y in range(0, height, 4):  # Skip pixels for speed
                for x in range(0, width, 4):
                    dist = math.sqrt((x - center_x)**2 + (y - center_y)**2)
                    vignette = 1.0 - 0.4 * (dist / max_dist) ** 2
                    for dy in range(min(4, height - y)):
                        for dx in range(min(4, width - x)):
                            img_array[y + dy, x + dx] = np.clip(
                                img_array[y + dy, x + dx] * vignette, 0, 255
                            ).astype(np.uint8)
            
            img = Image.fromarray(img_array)
            
            # Add a subtle radial light burst in the center
            draw = ImageDraw.Draw(img)
            burst_radius = min(width, height) // 3
            for r in range(burst_radius, 0, -2):
                alpha = int(15 * (r / burst_radius))
                bright = min(255, color_bottom[0] + 80)
                draw.ellipse(
                    [center_x - r, center_y - r, center_x + r, center_y + r],
                    fill=None,
                    outline=(bright, bright, bright + 20)
                )
            
            # Apply slight blur for smoothness
            img = img.filter(ImageFilter.GaussianBlur(radius=2))
            
            output_path = os.path.join(self.temp_dir, f"{video_id}_grad_{index}.png")
            img.save(output_path, quality=95)
            
            size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            logger.info(f"  Gradient scene saved: {size / 1024:.0f}KB (palette {palette_idx})")
            
            return {"success": True, "path": output_path}
            
        except Exception as e:
            logger.error(f"  Gradient generation failed: {e}")
            return {"success": False, "error": str(e)}
