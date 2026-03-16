import os
import base64
import logging
import asyncio
from typing import Dict, Any
import aiofiles

logger = logging.getLogger(__name__)


class VoiceGenerator:
    """
    Generate Hindi voiceover with 3-tier fallback:
    
    Tier 1: Sarvam AI Bulbul v3 (Aditya - sharp Hindi male voice, built for Indian languages)
    Tier 2: ElevenLabs (Prem - native Hindi male voice, high quality)
    Tier 3: Google Text-to-Speech (gTTS) - FREE, unlimited, decent quality
    
    Pipeline NEVER breaks due to voice quota issues.
    """
    
    def __init__(self):
        self.sarvam_available = False
        self.elevenlabs_available = False
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Tier 1: Sarvam AI
        sarvam_key = os.getenv("SARVAM_API_KEY")
        if sarvam_key:
            try:
                from sarvamai import SarvamAI
                self.sarvam_client = SarvamAI(api_subscription_key=sarvam_key)
                self.sarvam_available = True
                logger.info("✅ Sarvam AI initialized with Bulbul v3 (Aditya voice)")
            except Exception as e:
                logger.warning(f"⚠️ Sarvam AI init failed: {e}")
        
        # Tier 2: ElevenLabs
        elevenlabs_key = os.getenv("ELEVENLABS_API_KEY")
        if elevenlabs_key:
            try:
                from elevenlabs import ElevenLabs, VoiceSettings
                self.elevenlabs_client = ElevenLabs(api_key=elevenlabs_key)
                self.VoiceSettings = VoiceSettings
                self.elevenlabs_available = True
                self.elevenlabs_voice_id = "sY2peC9GbHX8NCy5enOe"  # Prem voice
                logger.info("✅ ElevenLabs initialized with Prem voice (backup)")
            except Exception as e:
                logger.warning(f"⚠️ ElevenLabs init failed: {e}")
        
        logger.info(f"✅ VoiceGenerator ready — Sarvam: {'✅' if self.sarvam_available else '❌'} | ElevenLabs: {'✅' if self.elevenlabs_available else '❌'} | gTTS: ✅ always")
    
    async def generate_voiceover(self, text: str, video_id: str) -> Dict[str, Any]:
        """
        Generate Hindi voiceover with automatic fallback.
        Tier 1: Sarvam AI Bulbul v3 (best for Hindi)
        Tier 2: ElevenLabs (premium quality)
        Tier 3: gTTS (free, always works)
        """
        # Tier 1: Sarvam AI
        if self.sarvam_available:
            result = await self._try_sarvam(text, video_id)
            if result["success"]:
                return result
            logger.warning(f"⚠️ Sarvam AI failed: {result.get('error', 'unknown')}")
        
        # Tier 2: ElevenLabs
        if self.elevenlabs_available:
            result = await self._try_elevenlabs(text, video_id)
            if result["success"]:
                return result
            logger.warning(f"⚠️ ElevenLabs failed: {result.get('error', 'unknown')}")
        
        # Tier 3: gTTS (always works)
        logger.info("🔄 Falling back to gTTS (free voice)...")
        return await self._try_gtts(text, video_id)
    
    async def _try_sarvam(self, text: str, video_id: str) -> Dict[str, Any]:
        """Tier 1: Sarvam AI Bulbul v3 — best Hindi TTS engine."""
        try:
            logger.info("🎙️ Generating voiceover with Sarvam AI (Aditya - Bulbul v3)...")
            
            # Sarvam has a 2500 char limit - chunk if needed
            chunks = self._chunk_text(text, max_chars=2400)
            all_audio_bytes = b""
            
            for i, chunk in enumerate(chunks):
                logger.info(f"  Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...")
                
                response = await asyncio.to_thread(
                    self.sarvam_client.text_to_speech.convert,
                    text=chunk,
                    target_language_code="hi-IN",
                    model="bulbul:v3",
                    speaker="aditya",
                    pace=1.15,  # Slightly fast for energetic "Curious Expert" feel
                    temperature=0.8,  # More expressive
                    output_audio_codec="mp3",
                    speech_sample_rate=24000
                )
                
                if response.audios and len(response.audios) > 0:
                    audio_bytes = base64.b64decode(response.audios[0])
                    all_audio_bytes += audio_bytes
                    logger.info(f"  ✅ Chunk {i+1}: {len(audio_bytes)} bytes")
                else:
                    return {"success": False, "error": "Sarvam returned empty audio"}
            
            # Save to file
            output_path = os.path.join(self.temp_dir, f"{video_id}_voiceover.mp3")
            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(all_audio_bytes)
            
            logger.info(f"✅ Sarvam AI voiceover: {output_path} ({len(all_audio_bytes)} bytes)")
            
            return {
                "success": True,
                "file_path": output_path,
                "size_bytes": len(all_audio_bytes),
                "engine": "sarvam_bulbul_v3"
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Sarvam AI failed: {error_msg[:200]}")
            return {"success": False, "error": error_msg[:200]}
    
    async def _try_elevenlabs(self, text: str, video_id: str) -> Dict[str, Any]:
        """Tier 2: ElevenLabs premium voice."""
        try:
            logger.info("🎙️ Generating voiceover with ElevenLabs (Prem - Hindi)...")
            
            voice_id = self.elevenlabs_voice_id
            
            try:
                audio_generator = self.elevenlabs_client.text_to_speech.convert(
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
                if "quota" in error_str.lower() or "401" in error_str:
                    return {"success": False, "error": f"ElevenLabs quota exhausted"}
                
                # Fallback to Adam voice
                logger.warning(f"⚠️ Prem voice failed, trying Adam...")
                voice_id = "pNInz6obpgDQGcFmaJgB"
                audio_generator = self.elevenlabs_client.text_to_speech.convert(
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
            
            audio_data = b""
            for chunk in audio_generator:
                audio_data += chunk
            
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
            return {"success": False, "error": str(e)[:200]}
    
    async def _try_gtts(self, text: str, video_id: str) -> Dict[str, Any]:
        """Tier 3: Google Text-to-Speech (FREE, always works)."""
        try:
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
    
    def _chunk_text(self, text: str, max_chars: int = 2400) -> list:
        """Split text into chunks respecting sentence boundaries."""
        if len(text) <= max_chars:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by Hindi/English sentence endings
        import re
        sentences = re.split(r'(?<=[।!?\.\n])\s*', text)
        
        for sentence in sentences:
            if not sentence.strip():
                continue
            if len(current_chunk) + len(sentence) + 2 <= max_chars:
                current_chunk += sentence + " "
            else:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + " "
        
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text[:max_chars]]
