import os
import logging
from typing import Dict, Any
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """
    Generate Hindi voiceover with 2-tier fallback:
    
    Tier 1: ElevenLabs (Prem - native Hindi male voice, high quality)
    Tier 2: Google Text-to-Speech (gTTS) - FREE, unlimited, decent quality
    
    Pipeline NEVER breaks due to voice quota issues.
    """
    
    def __init__(self):
        self.elevenlabs_available = False
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Try to initialize ElevenLabs
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if api_key:
            try:
                from elevenlabs import ElevenLabs, VoiceSettings
                self.client = ElevenLabs(api_key=api_key)
                self.VoiceSettings = VoiceSettings
                self.elevenlabs_available = True
                # Prem - Native Hindi Male Voice (Warm, Connectable and Clear)
                self.voice_id = "sY2peC9GbHX8NCy5enOe"
                logger.info("✅ ElevenLabs initialized with Prem voice (Hindi native)")
            except Exception as e:
                logger.warning(f"⚠️ ElevenLabs init failed: {e}")
        
        logger.info(f"✅ VoiceGenerator ready (ElevenLabs: {'✅' if self.elevenlabs_available else '❌'}, gTTS: ✅ always)")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate Hindi voiceover with automatic fallback.
        Tier 1: ElevenLabs (premium quality)
        Tier 2: gTTS (free, always works)
        """
        # Tier 1: Try ElevenLabs first
        if self.elevenlabs_available:
            result = await self._try_elevenlabs(text, video_id)
            if result["success"]:
                return result
            logger.warning(f"⚠️ ElevenLabs failed: {result.get('error', 'unknown')}")
            logger.info("🔄 Falling back to gTTS (free voice)...")
        
        # Tier 2: gTTS fallback (always works)
        return await self._try_gtts(text, video_id)
    
    async def _try_elevenlabs(self, text: str, video_id: str) -> Dict[str, Any]:
        """Tier 1: ElevenLabs premium voice."""
        try:
            logger.info("🎙️ Generating voiceover with ElevenLabs (Prem - Hindi)...")
            
            voice_id = self.voice_id
            
            try:
                audio_generator = self.client.text_to_speech.convert(
                    text=text,
                    voice_id=voice_id,
                    model_id="eleven_multilingual_v2",
                    voice_settings=self.VoiceSettings(
                        stability=0.5,
                        similarity_boost=0.75,
                        style=0.0,
                        use_speaker_boost=True
                    ),
                    output_format="mp3_44100_128"
                )
            except Exception as voice_error:
                error_str = str(voice_error)
                # Check if it's a quota issue - don't retry with Adam, just fail to gTTS
                if "quota" in error_str.lower() or "401" in error_str:
                    return {"success": False, "error": f"ElevenLabs quota exhausted: {error_str[:100]}"}
                
                # Fallback to Adam if Prem voice is not accessible
                logger.warning(f"⚠️ Prem voice failed ({voice_error}), trying Adam...")
                voice_id = "pNInz6obpgDQGcFmaJgB"
                audio_generator = self.client.text_to_speech.convert(
                    text=text,
                    voice_id=voice_id,
                    model_id="eleven_multilingual_v2",
                    voice_settings=self.VoiceSettings(
                        stability=0.5,
                        similarity_boost=0.75,
                        style=0.0,
                        use_speaker_boost=True
                    ),
                    output_format="mp3_44100_128"
                )
            
            # Collect audio data
            audio_data = b""
            for chunk in audio_generator:
                audio_data += chunk
            
            # Save to file
            output_path = os.path.join(self.temp_dir, f"{video_id}_voiceover.mp3")
            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(audio_data)
            
            logger.info(f"✅ ElevenLabs voiceover: {output_path} ({len(audio_data)} bytes)")
            
            return {
                "success": True,
                "file_path": output_path,
                "size_bytes": len(audio_data),
                "engine": "elevenlabs"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _try_gtts(self, text: str, video_id: str) -> Dict[str, Any]:
        """Tier 2: Google Text-to-Speech (FREE, always works)."""
        try:
            import asyncio
            logger.info("🎙️ Generating voiceover with gTTS (free Hindi voice)...")
            
            output_path = os.path.join(self.temp_dir, f"{video_id}_voiceover.mp3")
            
            def _generate():
                from gtts import gTTS
                tts = gTTS(text=text, lang='hi', slow=False)
                tts.save(output_path)
            
            await asyncio.to_thread(_generate)
            
            file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            logger.info(f"✅ gTTS voiceover: {output_path} ({file_size} bytes)")
            
            return {
                "success": True,
                "file_path": output_path,
                "size_bytes": file_size,
                "engine": "gtts"
            }
            
        except Exception as e:
            logger.error(f"❌ gTTS voiceover failed: {e}")
            return {"success": False, "error": f"gTTS failed: {str(e)}"}
