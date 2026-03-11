import os
import logging
import asyncio
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class VideoAssembler:
    """Assemble final video using MoviePy 2.x with Graceful Degradation and speed optimizations."""
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ VideoAssembler initialized (MoviePy 2.x) with Graceful Degradation")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[str],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """
        Assemble final video with Graceful Degradation.
        Uses 'ultrafast' preset for maximum speed in container environments.
        """
        try:
            logger.info(f"🎬 Assembling final video with {len(video_clips)} clips...")
            
            valid_clips = [c for c in video_clips if os.path.exists(c)]
            if not valid_clips:
                return {
                    "success": False,
                    "error": "No valid video clips found for assembly",
                    "error_details": {
                        "service": "moviepy",
                        "step": "assembly",
                        "message": "All clip files are missing or inaccessible"
                    }
                }
            
            if len(valid_clips) < len(video_clips):
                logger.warning(f"⚠️ Only {len(valid_clips)}/{len(video_clips)} clip files exist. Graceful degradation active.")
            
            # Run assembly in thread with timeout (5 minutes max)
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._assemble_sync, video_id, valid_clips, voiceover_path, topic
                    ),
                    timeout=300  # 5 minute timeout
                )
                return result
            except asyncio.TimeoutError:
                logger.error("❌ Video assembly timed out after 5 minutes")
                return {
                    "success": False,
                    "error": "Assembly timed out after 5 minutes",
                    "error_details": {
                        "service": "moviepy",
                        "step": "assembly",
                        "message": "Assembly timed out. The server may be under heavy load."
                    }
                }
            
        except Exception as e:
            logger.error(f"❌ Video assembly failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "error_details": {
                    "service": "moviepy",
                    "step": "assembly",
                    "message": str(e)
                }
            }
    
    def _assemble_sync(
        self,
        video_id: str,
        video_clips: List[str],
        voiceover_path: str,
        topic: str
    ) -> Dict[str, Any]:
        """
        Synchronous video assembly with MoviePy 2.x API.
        Optimized for speed with 'ultrafast' preset.
        """
        final_video = None
        voiceover = None
        clips = []
        
        try:
            from moviepy import (
                VideoFileClip,
                AudioFileClip,
                concatenate_videoclips,
                CompositeVideoClip,
                TextClip
            )
            
            logger.info("Loading video clips...")
            for clip_path in video_clips:
                try:
                    clip = VideoFileClip(clip_path)
                    clips.append(clip)
                    logger.info(f"  Loaded: {clip_path} ({clip.duration:.1f}s)")
                except Exception as e:
                    logger.warning(f"  Failed to load {clip_path}: {e}")
            
            if not clips:
                return {
                    "success": False,
                    "error": "Failed to load any video clips",
                    "error_details": {
                        "service": "moviepy",
                        "step": "clip_loading",
                        "message": "All clips failed to load"
                    }
                }
            
            # Load voiceover to get target duration
            logger.info("Loading voiceover...")
            voiceover = AudioFileClip(voiceover_path)
            target_duration = voiceover.duration
            
            logger.info(f"Target duration: {target_duration:.1f}s (matching audio exactly) from {len(clips)} clip(s)")
            
            # Graceful Degradation: Duplicate clips to fill target duration
            total_clip_duration = sum(c.duration for c in clips)
            
            if total_clip_duration < target_duration:
                logger.info(f"⚠️ Clips total {total_clip_duration:.1f}s < target {target_duration:.1f}s. Duplicating clips...")
                extended_clips = list(clips)
                
                while sum(c.duration for c in extended_clips) < target_duration:
                    for original_clip in clips:
                        extended_clips.append(original_clip.copy())
                        if sum(c.duration for c in extended_clips) >= target_duration:
                            break
                
                clips_to_concat = extended_clips
                logger.info(f"Extended to {len(clips_to_concat)} clips ({sum(c.duration for c in clips_to_concat):.1f}s total)")
            else:
                clips_to_concat = clips
            
            # Concatenate video clips
            logger.info("Concatenating clips...")
            final_video = concatenate_videoclips(clips_to_concat, method="compose")
            
            # Trim to match voiceover duration
            final_video = final_video.subclipped(0, min(final_video.duration, target_duration))
            
            # Set audio
            logger.info("Setting audio track...")
            trimmed_audio = voiceover.subclipped(0, target_duration)
            final_video = final_video.with_audio(trimmed_audio)
            
            # Add watermark text (non-critical - skip on error)
            logger.info("Adding AI-Generated watermark...")
            try:
                watermark = TextClip(
                    text="AI-Generated",
                    font_size=18,
                    color='white',
                    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
                ).with_position(('left', 'top')).with_duration(target_duration).with_opacity(0.5)
                
                final_video = CompositeVideoClip([final_video, watermark])
            except Exception as wm_error:
                logger.warning(f"⚠️ Watermark failed (non-critical): {wm_error}")
            
            # Export with SPEED-OPTIMIZED settings
            output_path = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
            logger.info(f"Exporting final video to {output_path} (ultrafast preset)...")
            
            final_video.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                fps=24,  # 24fps instead of 30 for faster encoding
                preset='ultrafast',  # FAST encoding for container environments
                threads=2,  # Container-friendly thread count
                ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-profile:v', 'baseline', '-level', '3.0'],
                logger=None
            )
            
            file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            logger.info(f"✅ Final video assembled: {output_path} ({file_size / 1024 / 1024:.1f} MB)")
            
            return {
                "success": True,
                "video_path": output_path,
                "duration": target_duration,
                "file_size": file_size,
                "clips_used": len(clips),
                "clips_extended_to": len(clips_to_concat) if len(clips_to_concat) > len(clips) else None
            }
            
        except Exception as e:
            logger.error(f"❌ MoviePy assembly error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "error_details": {
                    "service": "moviepy",
                    "step": "assembly",
                    "message": str(e)
                }
            }
        finally:
            # Always clean up clips to free memory
            for clip in clips:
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
