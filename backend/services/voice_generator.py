import os
import logging
from typing import Dict, Any
from elevenlabs import ElevenLabs, VoiceSettings
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """Generate Hindi voiceover using ElevenLabs with paid subscription."""
    
    def __init__(self):
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise ValueError("ELEVENLABS_API_KEY not found in environment")
        
        self.client = ElevenLabs(api_key=api_key)
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ ElevenLabs client initialized with PAID subscription")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate high-bitrate Hindi MP3 voiceover with ElevenLabs paid plan.
        
        Uses multilingual voices that support Hindi.
        """
        try:
            logger.info("🎙️ Generating voiceover with ElevenLabs (PAID)...")
            
            # Use a multilingual voice that supports Hindi
            # Adam is a multilingual voice that works well with Hindi
            voice_id = "pNInz6obpgDQGcFmaJgB"  # Adam - multilingual
            
            logger.info(f"Using voice ID: {voice_id} for Hindi text")
            
            # Generate audio with high quality settings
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
                output_format="mp3_44100_128"  # High bitrate for quality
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
