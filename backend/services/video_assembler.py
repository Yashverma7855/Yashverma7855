import os
import logging
import asyncio
import random
import re
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════
# SCENE COLOR THEMES — Each framework section gets unique colors
# ═══════════════════════════════════════════════════════════════
SCENE_THEMES = [
    # HOOK — Bold, attention-grabbing
    {"bg1": (220, 40, 60), "bg2": (50, 10, 30), "accent": (255, 200, 50), "text": (255, 255, 255), "emoji": "🔥", "label": "HOOK"},
    # WHY — Deep, emotional
    {"bg1": (100, 20, 180), "bg2": (20, 10, 60), "accent": (200, 150, 255), "text": (255, 255, 255), "emoji": "❓", "label": "WHY"},
    # WHERE — Earthy, origin
    {"bg1": (30, 130, 80), "bg2": (10, 40, 30), "accent": (100, 255, 180), "text": (255, 255, 255), "emoji": "📍", "label": "WHERE"},
    # WHEN — Golden, historical
    {"bg1": (200, 150, 30), "bg2": (60, 40, 10), "accent": (255, 220, 100), "text": (255, 255, 255), "emoji": "⏰", "label": "WHEN"},
    # HOW — Technical, blue
    {"bg1": (20, 100, 200), "bg2": (10, 30, 80), "accent": (100, 200, 255), "text": (255, 255, 255), "emoji": "⚙️", "label": "HOW"},
    # PAYOFF — Neon, mind-blowing
    {"bg1": (200, 50, 200), "bg2": (30, 10, 50), "accent": (255, 100, 255), "text": (255, 255, 255), "emoji": "💥", "label": "MIND-BLOW"},
]


class VideoAssembler:
    """
    2D Animated Video Assembler — Creates smooth cartoon-style animated videos.
    
    Each scene in the How/When/Where/Why framework gets:
    - Unique color theme with animated gradient background
    - Animated keyword text matching the script
    - Smooth crossfade transitions between scenes
    - Progress bar at top
    - No center subtitles
    """
    
    WIDTH = 1080
    HEIGHT = 1920
    FPS = 24
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Find available fonts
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
        
        logger.info("✅ VideoAssembler initialized (2D Animated Engine)")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[Dict[str, str]],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """Assemble 2D animated video from script segments + voiceover."""
        try:
            logger.info(f"🎬 Assembling 2D animated video for '{topic}'...")
            
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._assemble_animated, video_id, voiceover_path, caption_segments, topic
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
    
    def _assemble_animated(self, video_id, voiceover_path, caption_segments, topic):
        """Core assembly: Generate 2D animated frames + combine with audio."""
        from moviepy import AudioFileClip, VideoClip, CompositeVideoClip
        
        # Load voiceover
        logger.info("Loading voiceover...")
        voiceover = AudioFileClip(voiceover_path)
        target_duration = min(voiceover.duration, 60.0)
        if voiceover.duration > target_duration:
            voiceover = voiceover.subclipped(0, target_duration)
        logger.info(f"Target duration: {target_duration:.1f}s")
        
        # Prepare scene data — split captions into 6 scenes
        scenes = self._prepare_scenes(caption_segments, topic, target_duration)
        logger.info(f"Prepared {len(scenes)} scenes")
        
        # Pre-render key frames for each scene to speed up
        scene_cache = {}
        for i, scene in enumerate(scenes):
            scene_cache[i] = self._prerender_scene_elements(scene, i)
            logger.info(f"  Pre-rendered scene {i+1}: '{scene['keywords'][:30]}...'")
        
        # Create the animated video clip
        transition_duration = 0.5  # seconds for crossfade
        
        def make_frame(t):
            """Generate frame at time t."""
            # Determine which scene we're in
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
            
            # Generate current scene frame
            frame = self._render_scene_frame(scene, scene_idx, local_t, progress, scene_cache[scene_idx])
            
            # Check if we're in transition zone (last 0.5s of scene)
            if scene_idx < len(scenes) - 1:
                time_to_end = scene['duration'] - local_t
                if time_to_end < transition_duration and time_to_end > 0:
                    # Crossfade to next scene
                    next_scene = scenes[scene_idx + 1]
                    next_frame = self._render_scene_frame(next_scene, scene_idx + 1, 0, 0, scene_cache[scene_idx + 1])
                    alpha = 1.0 - (time_to_end / transition_duration)
                    frame = (frame * (1 - alpha) + next_frame * alpha).astype(np.uint8)
            
            # Add progress bar at top
            bar_width = int(self.WIDTH * (t / target_duration))
            frame[0:6, :bar_width] = [0, 220, 255]  # Cyan progress bar
            
            return frame
        
        logger.info(f"Creating {target_duration:.1f}s animated video at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_duration).with_fps(self.FPS)
        final = video.with_audio(voiceover)
        
        # Export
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
    
    def _prepare_scenes(self, caption_segments, topic, total_duration):
        """Split caption segments into 6 scenes matching the H/W/W/W framework."""
        # Ensure we have 6 caption segments
        if not caption_segments or len(caption_segments) == 0:
            caption_segments = [topic] * 6
        
        while len(caption_segments) < 6:
            caption_segments.append(caption_segments[-1])
        
        # Take first 6 segments
        captions = caption_segments[:6]
        
        # Scene durations (proportional to framework)
        # HOOK: short, WHY: medium, WHERE+WHEN: longer, HOW: medium, PAYOFF: short
        ratios = [0.12, 0.18, 0.20, 0.15, 0.20, 0.15]
        durations = [total_duration * r for r in ratios]
        
        scenes = []
        for i, (caption, dur) in enumerate(zip(captions, durations)):
            theme = SCENE_THEMES[i % len(SCENE_THEMES)]
            # Extract key words from caption for display
            keywords = self._extract_keywords(caption)
            scenes.append({
                'caption': caption,
                'keywords': keywords,
                'duration': dur,
                'theme': theme,
                'index': i
            })
        
        return scenes
    
    def _extract_keywords(self, text):
        """Extract display-worthy keywords from caption text."""
        # Remove common filler words, keep impactful ones
        text = re.sub(r'[।!?,.;:\-\[\]()]', ' ', text)
        words = text.split()
        # Keep first 4-6 meaningful words
        keywords = [w for w in words if len(w) > 1][:6]
        return ' '.join(keywords)
    
    def _prerender_scene_elements(self, scene, scene_idx):
        """Pre-render static elements for a scene to speed up frame generation."""
        theme = scene['theme']
        
        # Create gradient background
        bg = self._create_gradient(theme['bg1'], theme['bg2'])
        
        # Create floating circles/particles positions
        particles = []
        random.seed(scene_idx * 42)  # Deterministic per scene
        for _ in range(12):
            particles.append({
                'x': random.randint(50, self.WIDTH - 50),
                'y': random.randint(100, self.HEIGHT - 100),
                'r': random.randint(20, 80),
                'speed': random.uniform(0.3, 1.5),
                'phase': random.uniform(0, 2 * math.pi),
                'alpha': random.randint(30, 80)
            })
        
        return {
            'bg': bg,
            'particles': particles,
        }
    
    def _create_gradient(self, color1, color2):
        """Create a smooth vertical gradient background as numpy array."""
        gradient = np.zeros((self.HEIGHT, self.WIDTH, 3), dtype=np.uint8)
        for y in range(self.HEIGHT):
            ratio = y / self.HEIGHT
            # Non-linear gradient for more visual interest
            ratio = ratio * ratio  # Darker at top, lighter at bottom
            r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
            g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
            b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
            gradient[y, :] = [r, g, b]
        return gradient
    
    def _render_scene_frame(self, scene, scene_idx, local_t, progress, cache):
        """Render a single frame for a scene at time local_t."""
        theme = scene['theme']
        
        # Start with gradient background
        frame = cache['bg'].copy()
        
        # Convert to PIL for drawing
        img = Image.fromarray(frame)
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # 1. Animated floating particles/circles
        for p in cache['particles']:
            # Gentle floating animation
            offset_y = math.sin(local_t * p['speed'] + p['phase']) * 30
            offset_x = math.cos(local_t * p['speed'] * 0.7 + p['phase']) * 20
            x = int(p['x'] + offset_x)
            y = int(p['y'] + offset_y)
            r = p['r']
            alpha = p['alpha']
            color = (*theme['accent'], alpha)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
        
        # 2. Scene label at top (e.g., "🔥 HOOK", "❓ WHY")
        label_alpha = min(1.0, progress * 5) if progress < 0.2 else (min(1.0, (1 - progress) * 5) if progress > 0.8 else 1.0)
        if label_alpha > 0.1:
            try:
                label_font = ImageFont.truetype(self.font_path, 42)
            except Exception:
                label_font = ImageFont.load_default()
            label_text = f"{theme['emoji']} {theme['label']}"
            label_color = (*theme['accent'], int(label_alpha * 200))
            bbox = draw.textbbox((0, 0), label_text, font=label_font)
            lw = bbox[2] - bbox[0]
            draw.text(((self.WIDTH - lw) // 2, 80), label_text, font=label_font, fill=label_color)
        
        # 3. Large animated emoji in center
        emoji_scale = self._ease_out_back(min(1.0, progress * 3))  # Bounces in
        if emoji_scale > 0.05:
            try:
                emoji_size = int(120 * emoji_scale)
                emoji_font = ImageFont.truetype(self.font_path, max(20, emoji_size))
                emoji_text = theme['emoji']
                bbox = draw.textbbox((0, 0), emoji_text, font=emoji_font)
                ew = bbox[2] - bbox[0]
                # Gentle float
                float_y = int(math.sin(local_t * 2) * 15)
                draw.text(((self.WIDTH - ew) // 2, 350 + float_y), emoji_text, font=emoji_font, fill=(255, 255, 255, 220))
            except Exception:
                pass
        
        # 4. Keywords text — the main visual text matching the script
        keywords = scene['keywords']
        if keywords:
            words = keywords.split()
            # Animate words appearing one by one
            word_delay = 0.15  # seconds between each word appearing
            y_start = 650
            
            try:
                main_font = ImageFont.truetype(self.font_path, 72)
                sub_font = ImageFont.truetype(self.font_regular, 48)
            except Exception:
                main_font = ImageFont.load_default()
                sub_font = main_font
            
            for wi, word in enumerate(words):
                word_t = local_t - wi * word_delay
                if word_t < 0:
                    continue
                
                # Animate: slide up + fade in
                word_progress = min(1.0, word_t / 0.4)
                word_alpha = int(self._ease_out_cubic(word_progress) * 255)
                slide_offset = int((1 - self._ease_out_cubic(word_progress)) * 50)
                
                # Alternate between large and medium text for visual rhythm
                font = main_font if wi % 2 == 0 else sub_font
                color = theme['accent'] if wi % 2 == 0 else theme['text']
                
                bbox = draw.textbbox((0, 0), word, font=font)
                tw = bbox[2] - bbox[0]
                th = bbox[3] - bbox[1]
                
                x = (self.WIDTH - tw) // 2
                y = y_start + wi * (th + 25) + slide_offset
                
                # Only draw if on screen
                if y < self.HEIGHT - 200:
                    # Draw shadow
                    draw.text((x + 3, y + 3), word, font=font, fill=(0, 0, 0, word_alpha // 2))
                    # Draw text
                    draw.text((x, y), word, font=font, fill=(*color, word_alpha))
        
        # 5. Decorative lines/shapes
        line_progress = min(1.0, progress * 2)
        line_width = int(self.WIDTH * 0.6 * self._ease_out_cubic(line_progress))
        line_x = (self.WIDTH - line_width) // 2
        draw.rectangle([line_x, 580, line_x + line_width, 584], fill=(*theme['accent'], 150))
        
        # 6. Small bottom caption text (subtle, not intrusive)
        if progress > 0.1 and progress < 0.95:
            try:
                caption_font = ImageFont.truetype(self.font_regular, 32)
                caption_text = scene['caption'][:60]  # Trim to fit
                bbox = draw.textbbox((0, 0), caption_text, font=caption_font)
                cw = bbox[2] - bbox[0]
                cx = max(20, (self.WIDTH - cw) // 2)
                # Semi-transparent background for readability
                draw.rectangle([cx - 15, self.HEIGHT - 160, cx + cw + 15, self.HEIGHT - 115], fill=(0, 0, 0, 140))
                draw.text((cx, self.HEIGHT - 155), caption_text, font=caption_font, fill=(255, 255, 255, 200))
            except Exception:
                pass
        
        return np.array(img.convert('RGB'))
    
    # ─── EASING FUNCTIONS ──────────────────────────────────────
    
    def _ease_out_cubic(self, t):
        return 1 - (1 - t) ** 3
    
    def _ease_out_back(self, t):
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
    
    def _ease_in_out_sine(self, t):
        return -(math.cos(math.pi * t) - 1) / 2
