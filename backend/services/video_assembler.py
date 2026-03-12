import os
import logging
import asyncio
import random
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class VideoAssembler:
    """
    Assemble final video with:
    - 6 unique scenes (anti-repetition)
    - Ken Burns effect for static images
    - Graceful degradation
    - Speed-optimized encoding
    """
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ VideoAssembler initialized (Ken Burns + Anti-Repetition)")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[Dict[str, str]],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """
        Assemble final video from a mix of video clips and images.
        
        Args:
            video_clips: List of {"path": str, "type": "video"|"image"}
            voiceover_path: Path to voiceover MP3
            caption_segments: Hindi subtitle segments
            topic: Video topic
        """
        try:
            logger.info(f"🎬 Assembling final video with {len(video_clips)} assets...")
            
            # Validate assets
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
                    "error_details": {
                        "service": "moviepy",
                        "step": "assembly",
                        "message": "All asset files are missing"
                    }
                }
            
            logger.info(f"Valid assets: {len(valid_assets)} ({sum(1 for a in valid_assets if a['type']=='video')} videos, {sum(1 for a in valid_assets if a['type']=='image')} images)")
            
            # Run assembly in thread with timeout (5 minutes)
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._assemble_sync, video_id, valid_assets, voiceover_path, topic
                    ),
                    timeout=300
                )
                return result
            except asyncio.TimeoutError:
                logger.error("❌ Assembly timed out after 5 minutes")
                return {
                    "success": False,
                    "error": "Assembly timed out after 5 minutes",
                    "error_details": {
                        "service": "moviepy",
                        "step": "assembly",
                        "message": "Server under heavy load or video too complex"
                    }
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
    
    def _create_ken_burns_clip(self, image_path: str, duration: float, width: int = 1080, height: int = 1920) -> Any:
        """
        Create a Ken Burns (zoom-in/out) animated clip from a static image.
        Randomly selects zoom-in or zoom-out for variety.
        """
        from moviepy import ImageClip
        import numpy as np
        
        try:
            logger.info(f"  🎞️ Creating Ken Burns clip from {os.path.basename(image_path)} ({duration:.1f}s)")
            
            # Load image and resize to be larger than output for zoom room
            img_clip = ImageClip(image_path)
            
            # Calculate scale: start larger and zoom in, or start normal and zoom out
            zoom_type = random.choice(["zoom_in", "zoom_out"])
            
            if zoom_type == "zoom_in":
                start_scale = 1.3  # Start zoomed out
                end_scale = 1.0    # End at normal
            else:
                start_scale = 1.0  # Start normal
                end_scale = 1.3    # End zoomed in
            
            # Resize image to target aspect ratio with extra room for zoom
            max_scale = max(start_scale, end_scale)
            target_w = int(width * max_scale)
            target_h = int(height * max_scale)
            
            # Resize to fill at max scale
            img_w, img_h = img_clip.size
            scale_w = target_w / img_w
            scale_h = target_h / img_h
            fit_scale = max(scale_w, scale_h)
            
            new_w = int(img_w * fit_scale)
            new_h = int(img_h * fit_scale)
            
            resized = img_clip.resized((new_w, new_h))
            
            def make_frame(t):
                """Generate frame at time t with Ken Burns zoom effect."""
                progress = t / duration if duration > 0 else 0
                progress = min(1.0, max(0.0, progress))
                
                # Smooth easing
                eased = progress * progress * (3 - 2 * progress)
                
                current_scale = start_scale + (end_scale - start_scale) * eased
                
                # Calculate crop dimensions
                crop_w = int(width / current_scale * fit_scale)
                crop_h = int(height / current_scale * fit_scale)
                
                # Center crop
                center_x = new_w // 2
                center_y = new_h // 2
                
                x1 = max(0, center_x - crop_w // 2)
                y1 = max(0, center_y - crop_h // 2)
                x2 = min(new_w, x1 + crop_w)
                y2 = min(new_h, y1 + crop_h)
                
                # Get frame from resized image
                frame = resized.get_frame(0)
                cropped = frame[y1:y2, x1:x2]
                
                # Resize to exact output dimensions
                from PIL import Image
                pil_img = Image.fromarray(cropped)
                pil_img = pil_img.resize((width, height), Image.LANCZOS)
                return np.array(pil_img)
            
            from moviepy import VideoClip
            ken_burns_clip = VideoClip(make_frame, duration=duration)
            ken_burns_clip = ken_burns_clip.with_fps(24)
            
            logger.info(f"  ✅ Ken Burns clip created ({zoom_type}, {duration:.1f}s)")
            return ken_burns_clip
            
        except Exception as e:
            logger.error(f"  ❌ Ken Burns creation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # Ultimate fallback: static image clip
            from moviepy import ImageClip
            return ImageClip(image_path).with_duration(duration).resized((width, height))
    
    def _assemble_sync(
        self,
        video_id: str,
        assets: List[Dict[str, str]],
        voiceover_path: str,
        topic: str
    ) -> Dict[str, Any]:
        """
        Synchronous assembly with anti-repetition and Ken Burns.
        """
        final_video = None
        voiceover = None
        loaded_clips = []
        
        try:
            from moviepy import (
                VideoFileClip,
                AudioFileClip,
                concatenate_videoclips,
                CompositeVideoClip,
                TextClip,
                ImageClip
            )
            
            # Load voiceover to get target duration
            logger.info("Loading voiceover...")
            voiceover = AudioFileClip(voiceover_path)
            target_duration = voiceover.duration
            logger.info(f"Target duration: {target_duration:.1f}s")
            
            # Target resolution (9:16 vertical)
            target_width = 1080
            target_height = 1920
            
            # Calculate scene duration: divide audio evenly among scenes
            num_scenes = max(6, len(assets))
            scene_duration = target_duration / num_scenes
            
            logger.info(f"Creating {num_scenes} scenes @ {scene_duration:.1f}s each from {len(assets)} assets")
            
            # ── Create clips from assets ─────────────────────────────────
            scene_clips = []
            
            for idx, asset in enumerate(assets):
                asset_path = asset["path"]
                asset_type = asset["type"]
                
                try:
                    if asset_type == "video":
                        # Load video clip
                        clip = VideoFileClip(asset_path)
                        loaded_clips.append(clip)
                        
                        # Resize to target dimensions
                        clip_w, clip_h = clip.size
                        scale = max(target_width / clip_w, target_height / clip_h)
                        clip = clip.resized(scale)
                        
                        # Center crop to exact dimensions
                        clip = clip.cropped(
                            x_center=clip.w / 2,
                            y_center=clip.h / 2,
                            width=target_width,
                            height=target_height
                        )
                        
                        # Trim or loop to scene duration
                        if clip.duration >= scene_duration:
                            clip = clip.subclipped(0, scene_duration)
                        else:
                            # Loop the clip to fill duration
                            loops = int(scene_duration / clip.duration) + 1
                            clip = concatenate_videoclips([clip] * loops).subclipped(0, scene_duration)
                        
                        scene_clips.append(clip)
                        logger.info(f"  Scene {idx + 1}: Video clip ({scene_duration:.1f}s)")
                        
                    elif asset_type == "image":
                        # Create Ken Burns animated clip from image
                        kb_clip = self._create_ken_burns_clip(
                            asset_path, scene_duration, target_width, target_height
                        )
                        scene_clips.append(kb_clip)
                        logger.info(f"  Scene {idx + 1}: Ken Burns image ({scene_duration:.1f}s)")
                        
                except Exception as e:
                    logger.warning(f"  ⚠️ Asset {idx + 1} failed to load: {e}")
                    continue
            
            if not scene_clips:
                return {
                    "success": False,
                    "error": "No clips could be loaded",
                    "error_details": {"service": "moviepy", "step": "clip_loading", "message": "All clips failed"}
                }
            
            # ── ANTI-REPETITION: Fill to target duration with unique scenes ─
            total_clip_duration = sum(c.duration for c in scene_clips)
            
            if total_clip_duration < target_duration:
                shortfall = target_duration - total_clip_duration
                logger.info(f"⚠️ Shortfall: {shortfall:.1f}s. Filling with additional unique scenes...")
                
                # Create additional Ken Burns clips from existing images (with different zoom effects)
                image_assets = [a for a in assets if a["type"] == "image"]
                video_assets = [a for a in assets if a["type"] == "video"]
                
                fill_idx = 0
                while sum(c.duration for c in scene_clips) < target_duration:
                    remaining = target_duration - sum(c.duration for c in scene_clips)
                    fill_duration = min(scene_duration, remaining + 0.5)
                    
                    if fill_duration < 1:
                        break
                    
                    try:
                        if image_assets:
                            # Pick a different image each time (cycle through)
                            img_asset = image_assets[fill_idx % len(image_assets)]
                            fill_clip = self._create_ken_burns_clip(
                                img_asset["path"], fill_duration, target_width, target_height
                            )
                            scene_clips.append(fill_clip)
                            logger.info(f"  Fill scene: Ken Burns ({fill_duration:.1f}s)")
                        elif video_assets:
                            # Reuse a video clip but with different timing
                            vid_asset = video_assets[fill_idx % len(video_assets)]
                            clip = VideoFileClip(vid_asset["path"])
                            loaded_clips.append(clip)
                            clip_w, clip_h = clip.size
                            scale = max(target_width / clip_w, target_height / clip_h)
                            clip = clip.resized(scale).cropped(
                                x_center=clip.w / 2, y_center=clip.h / 2,
                                width=target_width, height=target_height
                            )
                            # Use different part of the video
                            start = min(fill_idx * 2, max(0, clip.duration - fill_duration))
                            clip = clip.subclipped(start, min(start + fill_duration, clip.duration))
                            scene_clips.append(clip)
                            logger.info(f"  Fill scene: Video segment ({fill_duration:.1f}s)")
                        else:
                            break
                    except Exception as e:
                        logger.warning(f"  Fill scene failed: {e}")
                        break
                    
                    fill_idx += 1
                    if fill_idx > 10:  # Safety limit
                        break
            
            # ── Concatenate all scenes ───────────────────────────────────
            logger.info(f"Concatenating {len(scene_clips)} scenes...")
            final_video = concatenate_videoclips(scene_clips, method="compose")
            
            # Trim to exact audio duration
            if final_video.duration > target_duration:
                final_video = final_video.subclipped(0, target_duration)
            
            # Set audio
            logger.info("Setting audio track...")
            trimmed_audio = voiceover.subclipped(0, min(target_duration, voiceover.duration))
            final_video = final_video.with_audio(trimmed_audio)
            
            # Add AI-Generated watermark
            logger.info("Adding AI-Generated watermark...")
            try:
                watermark = TextClip(
                    text="AI-Generated",
                    font_size=18,
                    color='white',
                    font='/usr/share/fonts/truetype/freefont/FreeSans.ttf'
                ).with_position(('left', 'top')).with_duration(target_duration).with_opacity(0.5)
                
                final_video = CompositeVideoClip([final_video, watermark])
            except Exception as wm_error:
                logger.warning(f"⚠️ Watermark failed (non-critical): {wm_error}")
            
            # ── Export with speed-optimized settings ─────────────────────
            output_path = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
            logger.info(f"Exporting to {output_path} (ultrafast preset)...")
            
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
            video_count = sum(1 for a in assets if a['type'] == 'video')
            image_count = sum(1 for a in assets if a['type'] == 'image')
            
            logger.info(f"✅ Final video: {output_path} ({file_size / 1024 / 1024:.1f}MB, {target_duration:.1f}s)")
            logger.info(f"   Scenes: {len(scene_clips)} total ({video_count} video + {image_count} image assets)")
            
            return {
                "success": True,
                "video_path": output_path,
                "duration": target_duration,
                "file_size": file_size,
                "scenes_used": len(scene_clips),
                "video_clips": video_count,
                "image_clips": image_count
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
