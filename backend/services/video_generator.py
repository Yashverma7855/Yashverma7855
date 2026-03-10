import os
import logging
import asyncio
import aiofiles
from typing import Dict, List, Any
import traceback

from .script_generator import ScriptGenerator
from .voice_generator import VoiceGenerator
from .visual_generator import VisualGenerator
from .video_assembler import VideoAssembler

logger = logging.getLogger(__name__)


class VideoGenerator:
    """Main orchestrator for video generation pipeline."""
    
    def __init__(self):
        self.script_gen = ScriptGenerator()
        self.voice_gen = VoiceGenerator()
        self.visual_gen = VisualGenerator()
        self.assembler = VideoAssembler()
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
    
    async def generate_complete_video(self, video_id: str, topic: str) -> Dict[str, Any]:
        """
        Complete video generation pipeline.
        
        Steps:
        1. Generate script with Gemini 2.0 Flash
        2. Generate voiceover with ElevenLabs
        3. Generate 6 video clips with fal.ai Luma
        4. Assemble with Creatomate
        5. Save locally
        """
        try:
            logger.info(f"🎬 Starting video generation for: {topic}")
            
            # Step 1: Generate script
            logger.info("📝 Step 1/4: Generating script with Gemini...")
            script_result = await self.script_gen.generate_script(topic)
            
            if not script_result["success"]:
                return {"success": False, "error": script_result.get("error")}
            
            script = script_result["script"]
            visual_prompts = script_result["visual_prompts"]
            caption_segments = script_result.get("caption_segments", [])
            
            logger.info(f"✅ Script generated: {len(script)} chars, {len(visual_prompts)} visual prompts")
            
            # Step 2: Generate voiceover
            logger.info("🎙️ Step 2/4: Generating voiceover with ElevenLabs...")
            voiceover_result = await self.voice_gen.generate_voiceover(
                text=script,
                video_id=video_id
            )
            
            if not voiceover_result["success"]:
                return {"success": False, "error": voiceover_result.get("error")}
            
            voiceover_path = voiceover_result["file_path"]
            logger.info(f"✅ Voiceover generated: {voiceover_path}")
            
            # Step 3: Generate visual clips
            logger.info("🎨 Step 3/4: Generating 6 video clips with fal.ai Luma...")
            visual_result = await self.visual_gen.generate_clips(visual_prompts, video_id)
            
            if not visual_result["success"]:
                return {"success": False, "error": visual_result.get("error")}
            
            video_clips = visual_result["clip_paths"]
            logger.info(f"✅ Generated {len(video_clips)} video clips")
            
            # Step 4: Assemble final video
            logger.info("🎬 Step 4/4: Assembling final video with Creatomate...")
            assembly_result = await self.assembler.assemble_video(
                video_id=video_id,
                video_clips=video_clips,
                voiceover_path=voiceover_path,
                caption_segments=caption_segments,
                topic=topic
            )
            
            if not assembly_result["success"]:
                return {"success": False, "error": assembly_result.get("error")}
            
            final_video_path = assembly_result["video_path"]
            logger.info(f"✅ Final video assembled: {final_video_path}")
            
            # AUTO-CLEANUP: Delete temporary clip files to save space
            logger.info("🧹 Cleaning up temporary files...")
            try:
                for clip_path in video_clips:
                    if os.path.exists(clip_path):
                        os.remove(clip_path)
                        logger.info(f"Deleted: {clip_path}")
                logger.info("✅ Cleanup complete")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Cleanup warning: {cleanup_error}")
            
            return {
                "success": True,
                "video_url": final_video_path,
                "script": script,
                "voiceover_path": voiceover_path,
                "video_clips": video_clips
            }
            
        except Exception as e:
            logger.error(f"❌ Video generation failed: {e}")
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e)
            }