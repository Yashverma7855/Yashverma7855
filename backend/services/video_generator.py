import os
import logging
import asyncio
import aiofiles
from typing import Dict, List, Any
import traceback
import json

from .script_generator import ScriptGenerator
from .voice_generator import VoiceGenerator
from .visual_generator import VisualGenerator
from .video_assembler import VideoAssembler
from .supabase_client import supabase_client

logger = logging.getLogger(__name__)


class VideoGenerator:
    """Main orchestrator for video generation pipeline with production-grade error tracking."""
    
    def __init__(self):
        self.script_gen = ScriptGenerator()
        self.voice_gen = VoiceGenerator()
        self.visual_gen = VisualGenerator()
        self.assembler = VideoAssembler()
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
    
    async def _update_step_status(self, video_id: str, step: str, status: str, details: dict = None):
        """Update video record with current step information."""
        try:
            update_data = {
                "updated_at": __import__('datetime').datetime.utcnow().isoformat()
            }
            
            if status == "failed" and details:
                service = details.get("service", "unknown")
                message = details.get("message", details.get("error", "Unknown error"))
                update_data["error"] = f"[{step}/{service}] {message}"
            
            await supabase_client.update_video(video_id, update_data)
        except Exception as e:
            logger.warning(f"Failed to update step status: {e}")
    
    async def generate_complete_video(self, video_id: str, topic: str) -> Dict[str, Any]:
        """
        Complete video generation pipeline with detailed step tracking.
        
        Steps:
        1. Generate script with Gemini
        2. Generate voiceover with ElevenLabs
        3. Generate video clips with fal.ai (with exponential backoff)
        4. Assemble final video with MoviePy (with graceful degradation)
        5. Auto-cleanup temporary files
        """
        try:
            logger.info(f"🎬 Starting video generation for: {topic}")
            
            # ── Step 1: Generate Script ──────────────────────────────────
            logger.info("📝 Step 1/4: Generating script with Gemini...")
            await self._update_step_status(video_id, "script", "processing")
            
            script_result = await self.script_gen.generate_script(topic)
            
            if not script_result["success"]:
                error_msg = script_result.get("error", "Script generation failed")
                await self._update_step_status(video_id, "script", "failed", {
                    "service": "gemini",
                    "message": error_msg
                })
                return {
                    "success": False,
                    "error": f"Script generation failed: {error_msg}",
                    "failed_step": "script",
                    "last_error": json.dumps({
                        "step": "script",
                        "service": "gemini",
                        "message": error_msg
                    })
                }
            
            script = script_result["script"]
            visual_prompts = script_result["visual_prompts"]
            caption_segments = script_result.get("caption_segments", [])
            
            logger.info(f"✅ Script generated: {len(script)} chars, {len(visual_prompts)} visual prompts")
            
            # ── Step 2: Generate Voiceover ───────────────────────────────
            logger.info("🎙️ Step 2/4: Generating voiceover with ElevenLabs...")
            await self._update_step_status(video_id, "voiceover", "processing")
            
            voiceover_result = await self.voice_gen.generate_voiceover(
                text=script,
                video_id=video_id
            )
            
            if not voiceover_result["success"]:
                error_msg = voiceover_result.get("error", "Voiceover generation failed")
                await self._update_step_status(video_id, "voiceover", "failed", {
                    "service": "elevenlabs",
                    "message": error_msg
                })
                return {
                    "success": False,
                    "error": f"Voiceover generation failed: {error_msg}",
                    "failed_step": "voiceover",
                    "last_error": json.dumps({
                        "step": "voiceover",
                        "service": "elevenlabs",
                        "message": error_msg
                    })
                }
            
            voiceover_path = voiceover_result["file_path"]
            logger.info(f"✅ Voiceover generated: {voiceover_path}")
            
            # ── Step 3: Generate Visual Clips (with Exponential Backoff) ─
            logger.info("🎨 Step 3/4: Generating video clips with fal.ai (Exponential Backoff enabled)...")
            await self._update_step_status(video_id, "video_clips", "processing")
            
            visual_result = await self.visual_gen.generate_clips(visual_prompts, video_id)
            
            if not visual_result["success"]:
                error_msg = visual_result.get("error", "Video clip generation failed")
                error_details = visual_result.get("error_details", {
                    "service": "fal.ai",
                    "message": error_msg
                })
                await self._update_step_status(video_id, "video_clips", "failed", error_details)
                return {
                    "success": False,
                    "error": f"Video clip generation failed: {error_msg}",
                    "failed_step": "video_clips",
                    "last_error": json.dumps(error_details)
                }
            
            video_clips = visual_result["clip_paths"]
            partial = visual_result.get("partial_failure", False)
            
            if partial:
                logger.warning(f"⚠️ Partial clip generation: {len(video_clips)} clips (graceful degradation active)")
            else:
                logger.info(f"✅ Generated {len(video_clips)} video clips")
            
            # ── Step 4: Assemble Final Video (with Graceful Degradation) ─
            logger.info("🎬 Step 4/4: Assembling final video (Graceful Degradation enabled)...")
            await self._update_step_status(video_id, "assembly", "processing")
            
            assembly_result = await self.assembler.assemble_video(
                video_id=video_id,
                video_clips=video_clips,
                voiceover_path=voiceover_path,
                caption_segments=caption_segments,
                topic=topic
            )
            
            if not assembly_result["success"]:
                error_msg = assembly_result.get("error", "Video assembly failed")
                error_details = assembly_result.get("error_details", {
                    "service": "moviepy",
                    "message": error_msg
                })
                await self._update_step_status(video_id, "assembly", "failed", error_details)
                return {
                    "success": False,
                    "error": f"Video assembly failed: {error_msg}",
                    "failed_step": "assembly",
                    "last_error": json.dumps(error_details)
                }
            
            final_video_path = assembly_result["video_path"]
            logger.info(f"✅ Final video assembled: {final_video_path}")
            
            # ── AUTO-CLEANUP: Delete temporary clip files ────────────────
            logger.info("🧹 Cleaning up temporary files...")
            try:
                for clip_path in video_clips:
                    if os.path.exists(clip_path):
                        os.remove(clip_path)
                        logger.info(f"  Deleted: {clip_path}")
                # Clean voiceover too
                if os.path.exists(voiceover_path):
                    os.remove(voiceover_path)
                    logger.info(f"  Deleted: {voiceover_path}")
                logger.info("✅ Cleanup complete")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Cleanup warning (non-critical): {cleanup_error}")
            
            return {
                "success": True,
                "video_url": final_video_path,
                "script": script,
                "partial_clips": partial,
                "duration": assembly_result.get("duration"),
                "file_size": assembly_result.get("file_size")
            }
            
        except Exception as e:
            logger.error(f"❌ Video generation failed: {e}")
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "last_error": json.dumps({
                    "step": "unknown",
                    "service": "pipeline",
                    "message": str(e)
                })
            }
