import os
import logging
from typing import Dict, Any
from google.cloud import texttospeech
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """Generate Hindi voiceover using Google Cloud Text-to-Speech."""
    
    def __init__(self):
        # Google Cloud TTS uses Application Default Credentials
        # No API key needed - uses service account or environment credentials
        self.client = texttospeech.TextToSpeechClient()
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        logger.info("✅ Google Cloud Text-to-Speech client initialized")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate high-quality Hindi MP3 voiceover using Google Cloud TTS.
        
        Uses WaveNet voices for natural-sounding speech.
        """
        try:
            logger.info("🎙️ Generating voiceover with Google Cloud TTS...")
            
            # Prepare the synthesis input
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            # Configure voice parameters for Hindi
            # Using Wavenet voice for high quality
            voice = texttospeech.VoiceSelectionParams(
                language_code="hi-IN",  # Hindi (India)
                name="hi-IN-Wavenet-A",  # Female Wavenet voice
                ssml_gender=texttospeech.SsmlVoiceGender.FEMALE
            )
            
            # Configure audio output - optimized for YouTube
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                sample_rate_hertz=48000,  # 48kHz for YouTube quality
                speaking_rate=1.0,  # Normal speaking rate
                pitch=0.0,  # Normal pitch
                volume_gain_db=0.0  # Normal volume
            )
            
            logger.info(f"Synthesizing Hindi text ({len(text)} characters)...")
            
            # Call the Text-to-Speech API
            response = self.client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            # Save to file
            output_path = os.path.join(self.temp_dir, f"{video_id}_voiceover.mp3")
            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(response.audio_content)
            
            logger.info(f"✅ Voiceover saved: {output_path} ({len(response.audio_content)} bytes)")
            
            return {
                "success": True,
                "file_path": output_path,
                "size_bytes": len(response.audio_content)
            }
            
        except Exception as e:
            logger.error(f"❌ Voiceover generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
