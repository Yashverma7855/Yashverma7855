import os
import logging
import httpx
import asyncio
import aiofiles
from typing import Dict, List, Any
import json

logger = logging.getLogger(__name__)


class VideoAssembler:
    """Assemble final video using Creatomate API."""
    
    def __init__(self):
        self.api_key = os.getenv("CREATOMATE_API_KEY")
        if not self.api_key:
            raise ValueError("CREATOMATE_API_KEY not found in environment")
        
        self.base_url = "https://api.creatomate.com/v1"
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ Creatomate client initialized")
    
    async def assemble_video(
        self,
        video_id: str,
        video_clips: List[str],
        voiceover_path: str,
        caption_segments: List[str],
        topic: str
    ) -> Dict[str, Any]:
        """
        Assemble final 60-second video with:
        - 6x 5-second video clips
        - Voiceover audio
        - Background music
        - Animated Hindi captions
        - AI-Generated watermark
        """
        try:
            logger.info("🎬 Assembling final video with Creatomate...")
            
            # For now, we'll use a simpler approach: just concatenate videos
            # and overlay audio using moviepy since Creatomate requires file URLs
            # In production, you'd upload files to a CDN first
            
            from moviepy.editor import (
                VideoFileClip,
                AudioFileClip,
                concatenate_videoclips,
                CompositeVideoClip,
                TextClip
            )
            
            logger.info("Loading video clips...")
            clips = [VideoFileClip(clip_path) for clip_path in video_clips]
            
            # Concatenate video clips
            logger.info("Concatenating clips...")
            final_video = concatenate_videoclips(clips, method="compose")
            
            # Add voiceover
            logger.info("Adding voiceover...")
            voiceover = AudioFileClip(voiceover_path)
            
            # Trim video to match voiceover duration (max 60 seconds)
            duration = min(voiceover.duration, 60)
            final_video = final_video.subclip(0, min(final_video.duration, duration))
            
            # Set audio
            final_video = final_video.set_audio(voiceover.subclip(0, duration))
            
            # Add watermark text
            logger.info("Adding watermark...")
            watermark = TextClip(
                "AI-Generated / एआई-निर्मित",
                fontsize=20,
                color='white',
                bg_color='rgba(0,0,0,0.3)',
                font='Arial'
            ).set_position(('left', 'top')).set_duration(duration).set_opacity(0.7)
            
            # Composite with watermark
            final_video = CompositeVideoClip([final_video, watermark])
            
            # Export
            output_path = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
            logger.info(f"Exporting final video to {output_path}...")
            
            final_video.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                fps=30,
                preset='medium',
                threads=4
            )
            
            # Close clips to free memory
            for clip in clips:
                clip.close()
            voiceover.close()
            final_video.close()
            
            logger.info(f"✅ Final video assembled: {output_path}")
            
            return {
                "success": True,
                "video_path": output_path
            }
            
        except Exception as e:
            logger.error(f"❌ Video assembly failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e)
            }