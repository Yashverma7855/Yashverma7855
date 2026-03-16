import os
import logging
import asyncio
import random
import re
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class VideoAssembler:
    """
    Assemble final video with:
    - 6 unique scenes (anti-repetition) + Ken Burns for images
    - "Scroll-Stopper" 2-word captions with neon-violet glow
    - Engagement progress bar (neon-cyan, fills 0-100%)
    - AI-Generated watermark
    - Ultrafast encoding
    """
    
    FONT_PATH = '/usr/share/fonts/truetype/freefont/FreeSans.ttf'
    FONT_BOLD_PATH = '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Validate fonts exist, fallback if needed
        if not os.path.exists(self.FONT_BOLD_PATH):
            self.FONT_BOLD_PATH = self.FONT_PATH
        if not os.path.exists(self.FONT_PATH):
            # Find any available TTF font
            import glob as g
            fonts = g.glob('/usr/share/fonts/**/*.ttf', recursive=True)
            if fonts:
                self.FONT_PATH = fonts[0]
                self.FONT_BOLD_PATH = fonts[0]
        
        logger.info("✅ VideoAssembler initialized (Captions + ProgressBar + KenBurns)")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[Dict[str, str]],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """Assemble final video from a mix of video clips and images."""
        try:
            logger.info(f"🎬 Assembling final video with {len(video_clips)} assets...")
            
            valid_assets = []
            for asset in video_clips:
                path = asset.get("path", asset) if isinstance(asset, dict) else asset
                asset_type = asset.get("type", "video") if isinstance(asset, dict) else "video"
                if os.path.exists(path):
                    valid_assets.append({"path": path, "type": asset_type})
                else:
                    logger.warning(f"⚠️ Asset not found: {path}")
            
            if not valid_assets:
                return {
                    "success": False,
                    "error": "No valid assets found for assembly",
                    "error_details": {"service": "moviepy", "step": "assembly", "message": "All asset files missing"}
                }
            
            logger.info(f"Valid: {len(valid_assets)} assets ({sum(1 for a in valid_assets if a['type']=='video')} vid, {sum(1 for a in valid_assets if a['type']=='image')} img)")
            
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._assemble_sync, video_id, valid_assets, voiceover_path, caption_segments, topic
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
    
    # ─── DYNAMIC 2D ANIMATION EFFECT ──────────────────────────────────
    
    def _create_ken_burns_clip(self, image_path, duration, width=1080, height=1920):
        """Create dynamic animated clip from static 2D illustration with varied effects."""
        from moviepy import ImageClip, VideoClip
        import numpy as np
        
        try:
            img_clip = ImageClip(image_path)
            
            # Pick a random animation style for variety
            anim_type = random.choice(["zoom_in", "zoom_out", "pan_left", "pan_right", "zoom_pan"])
            
            img_w, img_h = img_clip.size
            # Scale up more for panning room
            overscan = 1.4
            fit_scale = max((width * overscan) / img_w, (height * overscan) / img_h)
            new_w, new_h = int(img_w * fit_scale), int(img_h * fit_scale)
            resized = img_clip.resized((new_w, new_h))
            base_frame = resized.get_frame(0)
            
            def make_frame(t):
                progress = min(1.0, max(0.0, t / duration)) if duration > 0 else 0
                # Smooth easing
                eased = progress * progress * (3 - 2 * progress)
                
                if anim_type == "zoom_in":
                    scale = 1.0 + 0.3 * (1 - eased)
                    cx, cy = new_w // 2, new_h // 2
                elif anim_type == "zoom_out":
                    scale = 1.0 + 0.3 * eased
                    cx, cy = new_w // 2, new_h // 2
                elif anim_type == "pan_left":
                    scale = 1.1
                    pan_range = int(new_w * 0.15)
                    cx = new_w // 2 + int(pan_range * (1 - eased)) - pan_range // 2
                    cy = new_h // 2
                elif anim_type == "pan_right":
                    scale = 1.1
                    pan_range = int(new_w * 0.15)
                    cx = new_w // 2 - int(pan_range * (1 - eased)) + pan_range // 2
                    cy = new_h // 2
                else:  # zoom_pan combo
                    scale = 1.0 + 0.2 * eased
                    pan_range = int(new_w * 0.1)
                    cx = new_w // 2 + int(pan_range * (eased - 0.5))
                    cy = new_h // 2 + int(pan_range * 0.3 * (eased - 0.5))
                
                crop_w = int(width * scale)
                crop_h = int(height * scale)
                x1 = max(0, min(cx - crop_w // 2, new_w - crop_w))
                y1 = max(0, min(cy - crop_h // 2, new_h - crop_h))
                x2 = min(new_w, x1 + crop_w)
                y2 = min(new_h, y1 + crop_h)
                
                cropped = base_frame[y1:y2, x1:x2]
                from PIL import Image
                pil_img = Image.fromarray(cropped).resize((width, height), Image.LANCZOS)
                return np.array(pil_img)
            
            clip = VideoClip(make_frame, duration=duration).with_fps(24)
            return clip
            
        except Exception as e:
            logger.warning(f"  Animation effect failed: {e}, using static image")
            from moviepy import ImageClip
            return ImageClip(image_path).with_duration(duration).resized((width, height))
    
    # ─── 2-WORD SCROLL-STOPPER CAPTIONS ──────────────────────────────
    
    def _create_caption_overlays(self, script_text, target_duration, width=1080, height=1920):
        """
        Create 2-word-at-a-time caption overlays synced to audio.
        Style: Large, centered, bold white text with neon-violet outer glow.
        """
        from moviepy import TextClip, CompositeVideoClip, VideoClip
        import numpy as np
        
        logger.info("📝 Creating 2-word scroll-stopper captions...")
        
        # Split script into individual words
        words = re.split(r'\s+', script_text.strip())
        words = [w for w in words if w]
        
        if not words:
            return []
        
        # For 60-second videos, show 3-4 words at a time for better readability
        # Cap to max ~15 caption chunks to keep rendering fast
        words_per_chunk = max(3, len(words) // 15)  # Dynamic: more words = more per chunk
        chunks = []
        for i in range(0, len(words), words_per_chunk):
            chunk = ' '.join(words[i:i + words_per_chunk])
            chunks.append(chunk)
        
        # Hard cap at 15 chunks for performance
        if len(chunks) > 15:
            chunks = chunks[:15]
        
        if not chunks:
            return []
        
        # Calculate timing: distribute chunks evenly across duration
        chunk_duration = target_duration / len(chunks)
        
        caption_clips = []
        
        for idx, chunk_text in enumerate(chunks):
            start_time = idx * chunk_duration
            
            try:
                # Create the glow (violet stroke) layer
                glow_clip = TextClip(
                    text=chunk_text,
                    font_size=72,
                    color='white',
                    font=self.FONT_BOLD_PATH,
                    stroke_color='#8B5CF6',
                    stroke_width=5,
                    text_align='center',
                    size=(width - 120, None),
                    method='caption',
                ).with_position('center').with_start(start_time).with_duration(chunk_duration)
                
                # Create the sharp white text layer on top
                text_clip = TextClip(
                    text=chunk_text,
                    font_size=72,
                    color='white',
                    font=self.FONT_BOLD_PATH,
                    text_align='center',
                    size=(width - 120, None),
                    method='caption',
                ).with_position('center').with_start(start_time).with_duration(chunk_duration)
                
                caption_clips.append(glow_clip)
                caption_clips.append(text_clip)
                
            except Exception as e:
                logger.warning(f"  Caption chunk {idx} failed: {e}")
                continue
        
        logger.info(f"  Created {len(chunks)} caption chunks ({chunk_duration:.2f}s each)")
        return caption_clips
    
    # ─── ENGAGEMENT PROGRESS BAR ─────────────────────────────────────
    
    def _create_progress_bar(self, target_duration, width=1080, height=1920):
        """
        Create a neon-cyan progress bar at the top of the frame.
        Fills from 0% to 100% over the video duration.
        """
        from moviepy import VideoClip
        import numpy as np
        
        logger.info("📊 Creating engagement progress bar...")
        
        bar_height = 6  # Thin, elegant bar
        
        def make_progress_frame(t):
            frame = np.zeros((bar_height, width, 3), dtype=np.uint8)
            progress = min(1.0, t / target_duration) if target_duration > 0 else 0
            fill_width = int(progress * width)
            
            if fill_width > 0:
                # Neon cyan color: #00D9FF = (0, 217, 255)
                frame[:, :fill_width] = [0, 217, 255]
                
                # Add a bright glow tip at the leading edge
                glow_width = min(20, fill_width)
                if glow_width > 0:
                    start = max(0, fill_width - glow_width)
                    for x in range(start, fill_width):
                        brightness = 1.0 + 0.5 * ((x - start) / glow_width)
                        frame[:, x] = [
                            min(255, int(0 * brightness)),
                            min(255, int(230 * brightness)),
                            255
                        ]
            
            return frame
        
        progress_clip = VideoClip(make_progress_frame, duration=target_duration)
        progress_clip = progress_clip.with_fps(24).with_position(('left', 'top'))
        
        return progress_clip
    
    # ─── MAIN ASSEMBLY ───────────────────────────────────────────────
    
    def _assemble_sync(self, video_id, assets, voiceover_path, caption_segments, topic):
        """Synchronous assembly with captions, progress bar, Ken Burns."""
        final_video = None
        voiceover = None
        loaded_clips = []
        
        try:
            from moviepy import (
                VideoFileClip, AudioFileClip, concatenate_videoclips,
                CompositeVideoClip, TextClip, ImageClip
            )
            
            # Load voiceover
            logger.info("Loading voiceover...")
            voiceover = AudioFileClip(voiceover_path)
            # Cap at 60 seconds for YouTube Shorts
            target_duration = min(voiceover.duration, 60.0)
            logger.info(f"Target duration: {target_duration:.1f}s (voiceover: {voiceover.duration:.1f}s)")
            
            # Trim voiceover if longer than target
            if voiceover.duration > target_duration:
                voiceover = voiceover.subclipped(0, target_duration)
            
            target_width, target_height = 1080, 1920
            num_scenes = max(6, len(assets))
            scene_duration = target_duration / num_scenes
            
            # ── Create scene clips ───────────────────────────────────────
            scene_clips = []
            
            for idx, asset in enumerate(assets):
                try:
                    if asset["type"] == "video":
                        clip = VideoFileClip(asset["path"])
                        loaded_clips.append(clip)
                        clip_w, clip_h = clip.size
                        scale = max(target_width / clip_w, target_height / clip_h)
                        clip = clip.resized(scale)
                        clip = clip.cropped(
                            x_center=clip.w / 2, y_center=clip.h / 2,
                            width=target_width, height=target_height
                        )
                        if clip.duration >= scene_duration:
                            clip = clip.subclipped(0, scene_duration)
                        else:
                            loops = int(scene_duration / clip.duration) + 1
                            clip = concatenate_videoclips([clip] * loops).subclipped(0, scene_duration)
                        scene_clips.append(clip)
                        
                    elif asset["type"] == "image":
                        kb_clip = self._create_ken_burns_clip(
                            asset["path"], scene_duration, target_width, target_height
                        )
                        scene_clips.append(kb_clip)
                        
                except Exception as e:
                    logger.warning(f"  Asset {idx + 1} failed: {e}")
                    continue
            
            if not scene_clips:
                return {"success": False, "error": "No clips loaded", "error_details": {"service": "moviepy", "step": "clip_loading", "message": "All failed"}}
            
            # ── Anti-repetition fill ─────────────────────────────────────
            total_dur = sum(c.duration for c in scene_clips)
            if total_dur < target_duration:
                image_assets = [a for a in assets if a["type"] == "image"]
                fill_idx = 0
                while sum(c.duration for c in scene_clips) < target_duration:
                    remaining = target_duration - sum(c.duration for c in scene_clips)
                    fd = min(scene_duration, remaining + 0.5)
                    if fd < 1 or not image_assets:
                        break
                    try:
                        img_asset = image_assets[fill_idx % len(image_assets)]
                        fill_clip = self._create_ken_burns_clip(img_asset["path"], fd, target_width, target_height)
                        scene_clips.append(fill_clip)
                    except Exception:
                        break
                    fill_idx += 1
                    if fill_idx > 10:
                        break
            
            # ── Concatenate scenes ───────────────────────────────────────
            logger.info(f"Concatenating {len(scene_clips)} scenes...")
            base_video = concatenate_videoclips(scene_clips, method="compose")
            if base_video.duration > target_duration:
                base_video = base_video.subclipped(0, target_duration)
            
            # ── Build composite layers ───────────────────────────────────
            layers = [base_video]
            
            # Layer 1: Semi-transparent bottom gradient for caption readability
            try:
                import numpy as np
                def make_gradient_frame(t):
                    frame = np.zeros((target_height, target_width, 4), dtype=np.uint8)
                    # Bottom 30% gradient from transparent to semi-black
                    gradient_start = int(target_height * 0.6)
                    for y in range(gradient_start, target_height):
                        alpha = int(180 * ((y - gradient_start) / (target_height - gradient_start)))
                        frame[y, :, 3] = alpha  # Alpha channel
                    return frame[:, :, :3]  # Return RGB only
                
                from moviepy import VideoClip
                gradient_overlay = VideoClip(make_gradient_frame, duration=target_duration).with_fps(24)
                gradient_overlay = gradient_overlay.with_position((0, 0)).with_opacity(0.6)
                layers.append(gradient_overlay)
            except Exception as grad_err:
                logger.warning(f"  Gradient overlay failed (non-critical): {grad_err}")
            
            # Layer 2: Scroll-stopper 2-word captions
            try:
                # Build the full script text from caption_segments
                script_text = ' '.join(caption_segments) if caption_segments else topic
                caption_clips = self._create_caption_overlays(script_text, target_duration, target_width, target_height)
                layers.extend(caption_clips)
            except Exception as cap_err:
                logger.warning(f"  Captions failed (non-critical): {cap_err}")
            
            # Layer 3: Progress bar at top
            try:
                progress_bar = self._create_progress_bar(target_duration, target_width, target_height)
                layers.append(progress_bar)
            except Exception as pb_err:
                logger.warning(f"  Progress bar failed (non-critical): {pb_err}")
            
            # Layer 4: AI-Generated watermark
            try:
                watermark = TextClip(
                    text="AI-Generated",
                    font_size=16,
                    color='white',
                    font=self.FONT_PATH,
                ).with_position((10, 20)).with_duration(target_duration).with_opacity(0.4)
                layers.append(watermark)
            except Exception as wm_err:
                logger.warning(f"  Watermark failed (non-critical): {wm_err}")
            
            # ── Composite all layers ─────────────────────────────────────
            logger.info(f"Compositing {len(layers)} layers...")
            final_video = CompositeVideoClip(layers, size=(target_width, target_height))
            
            # Set audio
            trimmed_audio = voiceover.subclipped(0, min(target_duration, voiceover.duration))
            final_video = final_video.with_audio(trimmed_audio)
            
            # ── Export ───────────────────────────────────────────────────
            output_path = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
            logger.info(f"Exporting to {output_path} (ultrafast)...")
            
            final_video.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                fps=24,
                preset='ultrafast',
                threads=2,
                ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-profile:v', 'baseline', '-level', '3.0'],
                logger=None
            )
            
            file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            vid_count = sum(1 for a in assets if a['type'] == 'video')
            img_count = sum(1 for a in assets if a['type'] == 'image')
            
            logger.info(f"✅ Final video: {output_path} ({file_size / 1024 / 1024:.1f}MB, {target_duration:.1f}s)")
            
            return {
                "success": True,
                "video_path": output_path,
                "duration": target_duration,
                "file_size": file_size,
                "scenes_used": len(scene_clips),
                "video_clips": vid_count,
                "image_clips": img_count
            }
            
        except Exception as e:
            logger.error(f"❌ MoviePy assembly error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "error_details": {"service": "moviepy", "step": "assembly", "message": str(e)}
            }
        finally:
            for clip in loaded_clips:
                try:
                    clip.close()
                except Exception:
                    pass
            if voiceover:
                try:
                    voiceover.close()
                except Exception:
                    pass
            if final_video:
                try:
                    final_video.close()
                except Exception:
                    pass
