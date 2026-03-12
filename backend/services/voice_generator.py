import os
import logging
from typing import Dict, Any
from elevenlabs import ElevenLabs, VoiceSettings
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """Generate Hindi voiceover using ElevenLabs with native Hindi voice (Prem)."""
    
    def __init__(self):
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise ValueError("ELEVENLABS_API_KEY not found in environment")
        
        self.client = ElevenLabs(api_key=api_key)
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Prem - Native Hindi Male Voice (Warm, Connectable and Clear)
        self.voice_id = "sY2peC9GbHX8NCy5enOe"
        
        logger.info("✅ ElevenLabs initialized with Prem voice (Hindi native)")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate Hindi voiceover using Prem voice (native Hindi male).
        Falls back to Adam if Prem is unavailable.
        """
        try:
            logger.info("🎙️ Generating voiceover with ElevenLabs (Prem - Hindi)...")
            
            voice_id = self.voice_id
            
            try:
                audio_generator = self.client.text_to_speech.convert(
                    text=text,
                    voice_id=voice_id,
                    model_id="eleven_multilingual_v2",
                    voice_settings=VoiceSettings(
                        stability=0.5,
                        similarity_boost=0.75,
                        style=0.0,
                        use_speaker_boost=True
                    ),
                    output_format="mp3_44100_128"
                )
            except Exception as voice_error:
                # Fallback to Adam if Prem voice is not accessible
                logger.warning(f"⚠️ Prem voice failed ({voice_error}), falling back to Adam...")
                voice_id = "pNInz6obpgDQGcFmaJgB"
                audio_generator = self.client.text_to_speech.convert(
                    text=text,
                    voice_id=voice_id,
                    model_id="eleven_multilingual_v2",
                    voice_settings=VoiceSettings(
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
            
            logger.info(f"✅ Voiceover saved: {output_path} ({len(audio_data)} bytes)")
            
            return {
                "success": True,
                "file_path": output_path,
                "size_bytes": len(audio_data)
            }
            
        except Exception as e:
            logger.error(f"❌ Voiceover generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
