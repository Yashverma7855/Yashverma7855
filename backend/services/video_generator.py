import os
import logging
import asyncio
from typing import Dict, List, Any
import traceback

from .script_generator import ScriptGenerator
from .voice_generator import VoiceGenerator
from .visual_generator import VisualGenerator
from .video_assembler import VideoAssembler
from .supabase_client import supabase_client

logger = logging.getLogger(__name__)


class VideoGenerator:
    """Main orchestrator for video generation pipeline with real-time step tracking."""
    
    def __init__(self):
        self.script_gen = ScriptGenerator()
        self.voice_gen = VoiceGenerator()
        self.visual_gen = VisualGenerator()
        self.assembler = VideoAssembler()
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
    
    async def _update_step(self, video_id: str, step: str, is_error: bool = False, error_msg: str = None):
        """
        Update current pipeline step in database for real-time tracking.
        Uses the 'error' field with 'step:' prefix during processing.
        On error, stores the actual error message.
        """
        try:
            update_data = {
                "updated_at": __import__('datetime').datetime.utcnow().isoformat()
            }
            
            if is_error and error_msg:
                update_data["error"] = f"[{step}] {error_msg}"
            else:
                # Store step progress as "step:stepname" in error field
                update_data["error"] = f"step:{step}"
            
            await supabase_client.update_video(video_id, update_data)
        except Exception as e:
            logger.warning(f"Failed to update step status: {e}")
    
    async def generate_complete_video(self, video_id: str, topic: str, voice: str = "aditya") -> Dict[str, Any]:
        """
        Complete video generation pipeline with real-time step tracking.
        """
        try:
            logger.info(f"🎬 Starting video generation for: {topic} (voice: {voice})")
            
            # ── Step 1: Generate Script ──────────────────────────────────
            logger.info("📝 Step 1/4: Generating script with Gemini...")
            await self._update_step(video_id, "script")
            
            script_result = await self.script_gen.generate_script(topic)
            
            if not script_result["success"]:
                error_msg = script_result.get("error", "Script generation failed")
                await self._update_step(video_id, "script", is_error=True, error_msg=f"Gemini: {error_msg}")
                return {
                    "success": False,
                    "error": f"Script generation failed: {error_msg}",
                    "failed_step": "script"
                }
            
            script = script_result["script"]
            visual_prompts = script_result["visual_prompts"]
            caption_segments = script_result.get("caption_segments", [])
            seo_data = script_result.get("seo", {})
            
            logger.info(f"✅ Script generated: {len(script)} chars, {len(visual_prompts)} visual prompts")
            
            # Save SEO metadata to file
            if seo_data:
                try:
                    import json
                    seo_path = os.path.join(self.temp_dir, f"{video_id}_seo.json")
                    with open(seo_path, 'w', encoding='utf-8') as f:
                        json.dump({
                            "topic": topic,
                            "viral_title": seo_data.get("viral_title", ""),
                            "description": seo_data.get("description", ""),
                            "hashtags": seo_data.get("hashtags", []),
                            "script": script
                        }, f, ensure_ascii=False, indent=2)
                    logger.info(f"✅ SEO metadata saved: {seo_path}")
                except Exception as seo_err:
                    logger.warning(f"⚠️ SEO file save failed: {seo_err}")
            
            # ── Step 2: Generate Voiceover ───────────────────────────────
            logger.info("🎙️ Step 2/4: Generating voiceover with ElevenLabs...")
            await self._update_step(video_id, "voiceover")
            
            voiceover_result = await self.voice_gen.generate_voiceover(
                text=script,
                video_id=video_id,
                voice=voice
            )
            
            if not voiceover_result["success"]:
                error_msg = voiceover_result.get("error", "Voiceover generation failed")
                await self._update_step(video_id, "voiceover", is_error=True, error_msg=f"ElevenLabs: {error_msg}")
                return {
                    "success": False,
                    "error": f"Voiceover generation failed: {error_msg}",
                    "failed_step": "voiceover",
                    "script": script
                }
            
            voiceover_path = voiceover_result["file_path"]
            logger.info(f"✅ Voiceover generated: {voiceover_path}")
            
            # ── Step 3: Generate Visual Clips ────────────────────────────
            logger.info("🎨 Step 3/4: Generating visuals with Veo + Imagen...")
            await self._update_step(video_id, "video_clips")
            
            visual_result = await self.visual_gen.generate_clips(visual_prompts, video_id)
            
            if not visual_result["success"]:
                error_msg = visual_result.get("error", "Visual generation failed")
                await self._update_step(video_id, "video_clips", is_error=True, error_msg=f"Google AI: {error_msg}")
                return {
                    "success": False,
                    "error": f"Visual generation failed: {error_msg}",
                    "failed_step": "video_clips",
                    "script": script
                }
            
            video_clips = visual_result["clip_paths"]  # List of {path, type}
            partial = visual_result.get("partial_failure", False)
            
            if partial:
                logger.warning(f"⚠️ Partial: {len(video_clips)} clips (graceful degradation active)")
            else:
                logger.info(f"✅ Generated {len(video_clips)} video clips")
            
            # ── Step 4: Assemble Final Video ─────────────────────────────
            logger.info("🎬 Step 4/4: Assembling final video...")
            await self._update_step(video_id, "assembly")
            
            assembly_result = await self.assembler.assemble_video(
                video_id=video_id,
                video_clips=video_clips,
                voiceover_path=voiceover_path,
                caption_segments=caption_segments,
                topic=topic
            )
            
            if not assembly_result["success"]:
                error_msg = assembly_result.get("error", "Video assembly failed")
                await self._update_step(video_id, "assembly", is_error=True, error_msg=f"MoviePy: {error_msg}")
                return {
                    "success": False,
                    "error": f"Video assembly failed: {error_msg}",
                    "failed_step": "assembly",
                    "script": script
                }
            
            final_video_path = assembly_result.get("video_path") or assembly_result.get("file_path")
            logger.info(f"✅ Final video assembled: {final_video_path}")
            
            # ── AUTO-CLEANUP ─────────────────────────────────────────────
            logger.info("🧹 Cleaning up temporary files...")
            try:
                for clip in video_clips:
                    clip_path = clip.get("path", clip) if isinstance(clip, dict) else clip
                    if os.path.exists(clip_path):
                        os.remove(clip_path)
                if os.path.exists(voiceover_path):
                    os.remove(voiceover_path)
                logger.info("✅ Cleanup complete")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Cleanup warning: {cleanup_error}")
            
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
                "failed_step": "unknown"
            }
