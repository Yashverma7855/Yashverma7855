import os
import logging
from typing import Dict, Any
from elevenlabs import ElevenLabs, VoiceSettings
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """Generate Hindi voiceover using ElevenLabs with Prem voice."""
    
    def __init__(self):
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise ValueError("ELEVENLABS_API_KEY not found in environment")
        
        self.client = ElevenLabs(api_key=api_key)
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ ElevenLabs client initialized")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate high-bitrate Hindi MP3 voiceover.
        
        Will first try to find 'Prem' voice, otherwise use a Hindi-compatible voice.
        """
        try:
            logger.info("🎙️ Generating voiceover with ElevenLabs...")
            
            # Get available voices and find Hindi voice
            voice_id = await self._get_hindi_voice()
            
            logger.info(f"Using voice ID: {voice_id}")
            
            # Generate audio with high quality settings
            audio_generator = self.client.text_to_speech.convert(
                text=text,
                voice_id=voice_id,
                model_id="eleven_multilingual_v2",
                voice_settings=VoiceSettings(
                    stability=0.6,
                    similarity_boost=0.8,
                    style=0.5,
                    use_speaker_boost=True
                ),
                output_format="mp3_44100_128"  # High bitrate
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
    
    async def _get_hindi_voice(self) -> str:
        """
        Get a Hindi voice ID. Tries to find 'Prem' or other Hindi voices.
        """
        try:
            voices_response = self.client.voices.get_all()
            
            # Look for Prem first
            for voice in voices_response.voices:
                if 'prem' in voice.name.lower():
                    logger.info(f"Found Prem voice: {voice.voice_id}")
                    return voice.voice_id
            
            # Look for any Hindi voice
            for voice in voices_response.voices:
                if voice.labels and 'hindi' in str(voice.labels).lower():
                    logger.info(f"Found Hindi voice: {voice.name} ({voice.voice_id})")
                    return voice.voice_id
            
            # Fallback to first multilingual voice
            if voices_response.voices:
                voice = voices_response.voices[0]
                logger.warning(f"Using fallback voice: {voice.name} ({voice.voice_id})")
                return voice.voice_id
            
            raise Exception("No suitable voice found")
            
        except Exception as e:
            logger.error(f"Error getting voice: {e}")
            # Fallback to a common voice ID
            return "pNInz6obpgDQGcFmaJgB"  # Adam voice as fallback