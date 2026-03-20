import os
import logging
import asyncio
import random
import re
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

logger = logging.getLogger(__name__)


# Scene color themes for overlay tinting
SCENE_THEMES = [
    {"tint": (220, 40, 60), "accent": (255, 200, 50), "label": "HOOK"},
    {"tint": (100, 20, 180), "accent": (200, 150, 255), "label": "WHY"},
    {"tint": (30, 130, 80), "accent": (100, 255, 180), "label": "WHERE"},
    {"tint": (200, 150, 30), "accent": (255, 220, 100), "label": "WHEN"},
    {"tint": (20, 100, 200), "accent": (100, 200, 255), "label": "HOW"},
    {"tint": (200, 50, 200), "accent": (255, 100, 255), "label": "PAYOFF"},
]


class VideoAssembler:
    """
    2D Animated Video Assembler — Uses illustration images as backgrounds
    with smooth animated transitions. No center subtitles.
    """
    
    WIDTH = 1080
    HEIGHT = 1920
    FPS = 24
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        self.font_path = '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
        self.font_regular = '/usr/share/fonts/truetype/freefont/FreeSans.ttf'
        if not os.path.exists(self.font_path):
            import glob
            fonts = glob.glob('/usr/share/fonts/**/*Bold*.ttf', recursive=True)
            if fonts:
                self.font_path = fonts[0]
            else:
                fonts = glob.glob('/usr/share/fonts/**/*.ttf', recursive=True)
                if fonts:
                    self.font_path = fonts[0]
        if not os.path.exists(self.font_regular):
            self.font_regular = self.font_path
        
        logger.info("✅ VideoAssembler initialized (2D Animated + Image Backgrounds)")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[Dict[str, str]],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """Assemble 2D animated video with image backgrounds."""
        try:
            logger.info(f"🎬 Assembling video for '{topic}' with {len(video_clips)} visual assets...")
            
            # Extract image paths from video_clips
            image_paths = []
            for asset in video_clips:
                path = asset.get("path", asset) if isinstance(asset, dict) else asset
                if os.path.exists(path):
                    image_paths.append(path)
            
            logger.info(f"  Found {len(image_paths)} valid image assets")
            
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._assemble_animated, video_id, image_paths, voiceover_path, caption_segments, topic
                    ),
                    timeout=480
                )
                return result
            except asyncio.TimeoutError:
                logger.error("❌ Assembly timed out after 8 minutes")
                return {
                    "success": False,
                    "error": "Assembly timed out after 8 minutes",
                    "error_details": {"service": "moviepy", "step": "assembly", "message": "Timeout"}
                }
            
        except Exception as e:
            logger.error(f"❌ Assembly failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "error_details": {"service": "moviepy", "step": "assembly", "message": str(e)}
            }
    
    def _assemble_animated(self, video_id, image_paths, voiceover_path, caption_segments, topic):
        """Core assembly with image backgrounds + smooth animations + background music."""
        from moviepy import AudioFileClip, VideoClip, CompositeAudioClip
        from services.music_generator import generate_ambient_track
        
        # Load voiceover
        logger.info("Loading voiceover...")
        voiceover = AudioFileClip(voiceover_path)
        target_duration = min(voiceover.duration, 60.0)
        if voiceover.duration > target_duration:
            voiceover = voiceover.subclipped(0, target_duration)
        logger.info(f"Target duration: {target_duration:.1f}s")
        
        # Generate background music
        logger.info("🎵 Generating background music...")
        bgm_path = os.path.join(self.temp_dir, f"{video_id}_bgm.wav")
        try:
            generate_ambient_track(target_duration, style="lofi", output_path=bgm_path)
            bgm = AudioFileClip(bgm_path)
            if bgm.duration > target_duration:
                bgm = bgm.subclipped(0, target_duration)
            # Mix: voiceover at full volume, BGM at 15% volume
            from moviepy.audio.fx import MultiplyVolume
            bgm = bgm.with_effects([MultiplyVolume(factor=0.15)])
            mixed_audio = CompositeAudioClip([voiceover, bgm])
            logger.info("✅ Background music mixed with voiceover")
        except Exception as e:
            logger.warning(f"⚠️ BGM generation failed ({e}), using voiceover only")
            mixed_audio = voiceover
        
        # Prepare scenes
        scenes = self._prepare_scenes(caption_segments, image_paths, topic, target_duration)
        logger.info(f"Prepared {len(scenes)} scenes")
        
        # Pre-render scene backgrounds
        scene_cache = {}
        for i, scene in enumerate(scenes):
            scene_cache[i] = self._prerender_scene(scene, i)
            logger.info(f"  Pre-rendered scene {i+1}/{len(scenes)}")
        
        transition_dur = 0.6
        
        def make_frame(t):
            scene_idx = 0
            elapsed = 0
            for i, scene in enumerate(scenes):
                if t < elapsed + scene['duration']:
                    scene_idx = i
                    break
                elapsed += scene['duration']
            else:
                scene_idx = len(scenes) - 1
            
            scene = scenes[scene_idx]
            scene_start = sum(s['duration'] for s in scenes[:scene_idx])
            local_t = t - scene_start
            progress = local_t / scene['duration'] if scene['duration'] > 0 else 0
            
            # Render current scene
            frame = self._render_frame(scene, scene_idx, local_t, progress, scene_cache[scene_idx])
            
            # Crossfade transition
            if scene_idx < len(scenes) - 1:
                time_to_end = scene['duration'] - local_t
                if time_to_end < transition_dur and time_to_end > 0:
                    next_scene = scenes[scene_idx + 1]
                    next_frame = self._render_frame(next_scene, scene_idx + 1, 0.01, 0.01, scene_cache[scene_idx + 1])
                    alpha = 1.0 - (time_to_end / transition_dur)
                    # Smooth eased transition
                    alpha = alpha * alpha * (3 - 2 * alpha)
                    frame = (frame.astype(np.float32) * (1 - alpha) + next_frame.astype(np.float32) * alpha).astype(np.uint8)
            
            # Progress bar at very top
            bar_width = int(self.WIDTH * (t / target_duration))
            frame[0:5, :bar_width] = [0, 220, 255]
            
            return frame
        
        logger.info(f"Creating {target_duration:.1f}s video at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_duration).with_fps(self.FPS)
        final = video.with_audio(mixed_audio)
        
        output_path = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
        logger.info(f"Exporting to {output_path}...")
        
        final.write_videofile(
            output_path,
            fps=self.FPS,
            codec='libx264',
            audio_codec='aac',
            preset='ultrafast',
            threads=2,
            logger=None,
            ffmpeg_params=[
                '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart',
                '-profile:v', 'baseline',
                '-level', '3.0'
            ]
        )
        
        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        logger.info(f"✅ Video exported: {output_path} ({file_size / 1024 / 1024:.1f}MB)")
        
        return {
            "success": True,
            "file_path": output_path,
            "file_size": file_size,
            "duration": target_duration
        }
    
    def _prepare_scenes(self, caption_segments, image_paths, topic, total_duration):
        """Prepare 6 scenes with images and captions."""
        if not caption_segments:
            caption_segments = [topic] * 6
        while len(caption_segments) < 6:
            caption_segments.append(caption_segments[-1])
        captions = caption_segments[:6]
        
        # Ensure we have 6 images (cycle if fewer)
        if not image_paths:
            image_paths = []
        while len(image_paths) < 6:
            if image_paths:
                image_paths.append(image_paths[len(image_paths) % len(image_paths)])
            else:
                image_paths.append(None)
        images = image_paths[:6]
        
        # Duration distribution
        ratios = [0.12, 0.18, 0.20, 0.15, 0.20, 0.15]
        durations = [total_duration * r for r in ratios]
        
        scenes = []
        for i, (caption, img_path, dur) in enumerate(zip(captions, images, durations)):
            theme = SCENE_THEMES[i % len(SCENE_THEMES)]
            scenes.append({
                'caption': caption,
                'image_path': img_path,
                'duration': dur,
                'theme': theme,
                'index': i
            })
        return scenes
    
    def _prerender_scene(self, scene, scene_idx):
        """Pre-render the background for a scene."""
        img_path = scene['image_path']
        theme = scene['theme']
        
        if img_path and os.path.exists(img_path):
            # Load and process the illustration image
            try:
                img = Image.open(img_path).convert('RGB')
                # Resize to cover the full frame (crop to 9:16)
                img_ratio = img.width / img.height
                target_ratio = self.WIDTH / self.HEIGHT
                
                if img_ratio > target_ratio:
                    # Image is wider — fit height, crop width
                    new_h = self.HEIGHT
                    new_w = int(img_ratio * new_h)
                    img = img.resize((new_w, new_h), Image.LANCZOS)
                    left = (new_w - self.WIDTH) // 2
                    img = img.crop((left, 0, left + self.WIDTH, self.HEIGHT))
                else:
                    # Image is taller — fit width, crop height
                    new_w = self.WIDTH
                    new_h = int(new_w / img_ratio)
                    img = img.resize((new_w, new_h), Image.LANCZOS)
                    top = (new_h - self.HEIGHT) // 2
                    img = img.crop((0, top, self.WIDTH, top + self.HEIGHT))
                
                bg = np.array(img)
                logger.info(f"  Scene {scene_idx+1}: Using illustration image")
            except Exception as e:
                logger.warning(f"  Scene {scene_idx+1}: Image load failed ({e}), using gradient")
                bg = self._create_gradient(theme['tint'])
        else:
            # No image — create animated gradient
            bg = self._create_gradient(theme['tint'])
            logger.info(f"  Scene {scene_idx+1}: Using gradient background")
        
        # Generate particle positions for floating animation
        random.seed(scene_idx * 42)
        particles = []
        for _ in range(8):
            particles.append({
                'x': random.randint(50, self.WIDTH - 50),
                'y': random.randint(100, self.HEIGHT - 100),
                'r': random.randint(15, 50),
                'speed': random.uniform(0.5, 1.8),
                'phase': random.uniform(0, 2 * math.pi),
            })
        
        return {'bg': bg, 'particles': particles}
    
    def _create_gradient(self, color):
        """Create gradient background from a theme color."""
        gradient = np.zeros((self.HEIGHT, self.WIDTH, 3), dtype=np.uint8)
        for y in range(self.HEIGHT):
            ratio = (y / self.HEIGHT) ** 1.5
            r = int(color[0] * (1 - ratio) * 0.6)
            g = int(color[1] * (1 - ratio) * 0.6)
            b = int(color[2] * (1 - ratio) * 0.6)
            gradient[y, :] = [max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))]
        return gradient
    
    def _render_frame(self, scene, scene_idx, local_t, progress, cache):
        """Render a single frame — image background + animated overlay."""
        theme = scene['theme']
        bg = cache['bg'].copy()
        
        # Ken Burns effect on background — slow zoom + pan
        bg = self._apply_ken_burns(bg, local_t, scene['duration'], scene_idx)
        
        # Convert to PIL for drawing overlays
        img = Image.fromarray(bg)
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # 1. Subtle dark vignette at top and bottom for text readability
        for y in range(200):
            alpha = int(180 * (1 - y / 200))
            draw.rectangle([0, y, self.WIDTH, y + 1], fill=(0, 0, 0, alpha))
        for y in range(self.HEIGHT - 200, self.HEIGHT):
            alpha = int(150 * ((y - (self.HEIGHT - 200)) / 200))
            draw.rectangle([0, y, self.WIDTH, y + 1], fill=(0, 0, 0, alpha))
        
        # 2. Floating accent particles (subtle, semi-transparent)
        for p in cache['particles']:
            offset_y = math.sin(local_t * p['speed'] + p['phase']) * 25
            offset_x = math.cos(local_t * p['speed'] * 0.7 + p['phase']) * 15
            x = int(p['x'] + offset_x)
            y = int(p['y'] + offset_y)
            r = p['r']
            color = (*theme['accent'], 40)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
        
        # 3. Scene label badge at top-left
        label_alpha = min(1.0, progress * 4) if progress < 0.2 else (min(1.0, (1 - progress) * 4) if progress > 0.8 else 1.0)
        if label_alpha > 0.1:
            try:
                label_font = ImageFont.truetype(self.font_path, 36)
                label_text = theme['label']
                bbox = draw.textbbox((0, 0), label_text, font=label_font)
                lw = bbox[2] - bbox[0]
                # Draw badge background
                badge_alpha = int(label_alpha * 180)
                draw.rounded_rectangle([30, 50, 60 + lw, 100], radius=12, fill=(*theme['accent'], badge_alpha))
                draw.text((45, 55), label_text, font=label_font, fill=(0, 0, 0, int(label_alpha * 255)))
            except Exception:
                pass
        
        # 4. Progress bar glow effect
        bar_progress = progress
        bar_width = int(self.WIDTH * bar_progress)
        if bar_width > 0:
            draw.rectangle([0, 0, bar_width, 5], fill=(0, 220, 255, 200))
            # Glow
            draw.rectangle([max(0, bar_width - 30), 0, bar_width, 8], fill=(0, 220, 255, 120))
        
        return np.array(img.convert('RGB'))
    
    def _apply_ken_burns(self, frame, local_t, duration, scene_idx):
        """Apply smooth Ken Burns zoom + pan on the background image."""
        h, w = frame.shape[:2]
        if h < 10 or w < 10:
            return frame
        
        progress = local_t / duration if duration > 0 else 0
        eased = progress * progress * (3 - 2 * progress)
        
        # Different animation per scene
        anim = scene_idx % 4
        zoom = 1.0
        cx, cy = w // 2, h // 2
        
        if anim == 0:  # Slow zoom in
            zoom = 1.0 + 0.15 * eased
        elif anim == 1:  # Slow zoom out
            zoom = 1.15 - 0.15 * eased
        elif anim == 2:  # Pan right
            zoom = 1.1
            cx = int(w * (0.45 + 0.1 * eased))
        else:  # Pan left
            zoom = 1.1
            cx = int(w * (0.55 - 0.1 * eased))
        
        # Calculate crop
        crop_w = int(w / zoom)
        crop_h = int(h / zoom)
        x1 = max(0, min(cx - crop_w // 2, w - crop_w))
        y1 = max(0, min(cy - crop_h // 2, h - crop_h))
        
        cropped = frame[y1:y1 + crop_h, x1:x1 + crop_w]
        
        # Resize back to original size
        from PIL import Image as PILImage
        pil_img = PILImage.fromarray(cropped).resize((w, h), PILImage.LANCZOS)
        return np.array(pil_img)
    
    # Easing functions
    def _ease_out_cubic(self, t):
        return 1 - (1 - t) ** 3
