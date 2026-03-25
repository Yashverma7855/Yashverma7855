"""Sarvam AI Voice Client — bulbul:v3 TTS for Logic Lab.
Supports 30+ Hindi/Hinglish voices with full model configuration.
"""
import os
import logging
import wave
import struct
from typing import Optional

logger = logging.getLogger(__name__)

# All available Sarvam bulbul:v3 voices
SARVAM_VOICES = {
    # Male voices
    "shubh": {"name": "Shubh", "gender": "male", "desc": "Professional & Clear", "emoji": "🎙️"},
    "aditya": {"name": "Aditya", "gender": "male", "desc": "Sharp & Energetic", "emoji": "⚡"},
    "arvind": {"name": "Arvind", "gender": "male", "desc": "Authoritative", "emoji": "👔"},
    "amartya": {"name": "Amartya", "gender": "male", "desc": "Deep & Warm", "emoji": "🎯"},
    "amol": {"name": "Amol", "gender": "male", "desc": "Friendly & Casual", "emoji": "😊"},
    "raghav": {"name": "Raghav", "gender": "male", "desc": "Youthful", "emoji": "🔥"},
    "karthik": {"name": "Karthik", "gender": "male", "desc": "South Indian", "emoji": "🌴"},
    "neel": {"name": "Neel", "gender": "male", "desc": "Calm & Composed", "emoji": "🧘"},
    # Female voices
    "ritu": {"name": "Ritu", "gender": "female", "desc": "Engaging & Warm", "emoji": "🌸"},
    "mansi": {"name": "Mansi", "gender": "female", "desc": "Expressive", "emoji": "✨"},
    "mitali": {"name": "Mitali", "gender": "female", "desc": "Soft & Soothing", "emoji": "🎶"},
    "priya": {"name": "Priya", "gender": "female", "desc": "Energetic & Bold", "emoji": "💪"},
    "kavya": {"name": "Kavya", "gender": "female", "desc": "News Anchor", "emoji": "📺"},
    "shruti": {"name": "Shruti", "gender": "female", "desc": "Friendly", "emoji": "🤝"},
    "tanvi": {"name": "Tanvi", "gender": "female", "desc": "Storyteller", "emoji": "📖"},
    "maya": {"name": "Maya", "gender": "female", "desc": "Professional", "emoji": "💼"},
}


class SarvamClient:
    """Sarvam AI TTS client using bulbul:v3."""

    def __init__(self):
        self.api_key = os.getenv("SARVAM_API_KEY", "")
        self.model = "bulbul:v3"
        self._sdk_available = False
        try:
            import sarvamai
            self._sdk_available = True
            logger.info(f"✅ SarvamClient initialized (model: {self.model}, key: {self.api_key[:12]}...)")
        except ImportError:
            logger.warning("⚠️ sarvamai SDK not installed, will use HTTP fallback")

    @staticmethod
    def get_voices():
        """Return all available voices."""
        return SARVAM_VOICES

    @staticmethod
    def get_voice_info(voice_id: str):
        """Get info about a specific voice."""
        return SARVAM_VOICES.get(voice_id, {"name": voice_id, "gender": "unknown", "desc": "", "emoji": "🎤"})

    async def generate_speech(self, text: str, voice: str = "shubh",
                               output_path: str = None) -> Optional[str]:
        """Generate speech audio from text using Sarvam AI bulbul:v3."""
        if not output_path:
            output_path = f"/app/backend/temp/sarvam_{voice}.wav"

        logger.info(f"🎤 Generating voice [{voice}] ({len(text)} chars)...")

        # Split long text into chunks (Sarvam has a ~500 char limit per call)
        chunks = self._split_text(text, max_chars=450)
        logger.info(f"  Split into {len(chunks)} chunks")

        all_audio = []
        for i, chunk in enumerate(chunks):
            try:
                audio_data = await self._generate_chunk(chunk, voice)
                if audio_data:
                    all_audio.append(audio_data)
                    logger.info(f"  ✅ Chunk {i+1}/{len(chunks)} done ({len(audio_data)} bytes)")
                else:
                    logger.warning(f"  ⚠️ Chunk {i+1} failed, using silence")
                    all_audio.append(self._generate_silence(1.0))
            except Exception as e:
                logger.error(f"  ❌ Chunk {i+1} error: {e}")
                all_audio.append(self._generate_silence(1.0))

        if not all_audio:
            logger.error("❌ No audio generated")
            return None

        # Concatenate all chunks into single WAV
        self._merge_wav(all_audio, output_path)
        size_kb = os.path.getsize(output_path) / 1024
        logger.info(f"✅ Voice generated: {output_path} ({size_kb:.0f}KB)")
        return output_path

    async def _generate_chunk(self, text: str, voice: str) -> Optional[bytes]:
        """Generate speech for a single chunk."""
        if self._sdk_available:
            return await self._generate_via_sdk(text, voice)
        return await self._generate_via_http(text, voice)

    async def _generate_via_sdk(self, text: str, voice: str) -> Optional[bytes]:
        """Use sarvamai Python SDK."""
        import asyncio
        try:
            def _call():
                import sarvamai
                response = sarvamai.TextToSpeech.generate(
                    input=text,
                    model=self.model,
                    speaker=voice,
                    api_key=self.api_key,
                )
                return response

            response = await asyncio.to_thread(_call)

            if hasattr(response, 'audios') and response.audios:
                import base64
                return base64.b64decode(response.audios[0])
            elif hasattr(response, 'audio') and response.audio:
                if isinstance(response.audio, bytes):
                    return response.audio
                import base64
                return base64.b64decode(response.audio)
            else:
                logger.warning(f"Unexpected Sarvam response type: {type(response)}")
                return None
        except Exception as e:
            logger.error(f"SDK error: {e}")
            return await self._generate_via_http(text, voice)

    async def _generate_via_http(self, text: str, voice: str) -> Optional[bytes]:
        """HTTP fallback for Sarvam API."""
        import httpx
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(
                    "https://api.sarvam.ai/text-to-speech",
                    json={
                        "inputs": [text],
                        "target_language_code": "hi-IN",
                        "speaker": voice,
                        "model": self.model,
                    },
                    headers={"API-Subscription-Key": self.api_key}
                )
                if r.status_code == 200:
                    data = r.json()
                    if "audios" in data and data["audios"]:
                        import base64
                        return base64.b64decode(data["audios"][0])
                else:
                    logger.error(f"HTTP TTS error {r.status_code}: {r.text[:200]}")
                    return None
        except Exception as e:
            logger.error(f"HTTP TTS error: {e}")
            return None

    def _generate_silence(self, duration_s: float, sample_rate: int = 22050) -> bytes:
        """Generate silence WAV data."""
        import numpy as np
        samples = int(duration_s * sample_rate)
        silence = np.zeros(samples, dtype=np.int16)
        return silence.tobytes()

    def _merge_wav(self, audio_chunks: list, output_path: str):
        """Merge multiple WAV audio chunks into a single file."""
        import io
        all_frames = b''
        sample_rate = 22050
        sample_width = 2
        channels = 1

        for chunk in audio_chunks:
            if not chunk:
                continue
            try:
                bio = io.BytesIO(chunk)
                with wave.open(bio, 'rb') as wf:
                    sample_rate = wf.getframerate()
                    sample_width = wf.getsampwidth()
                    channels = wf.getnchannels()
                    all_frames += wf.readframes(wf.getnframes())
            except Exception:
                # Raw PCM data
                all_frames += chunk

        with wave.open(output_path, 'wb') as out:
            out.setnchannels(channels)
            out.setsampwidth(sample_width)
            out.setframerate(sample_rate)
            out.writeframes(all_frames)

    def _split_text(self, text: str, max_chars: int = 450) -> list:
        """Split text into chunks at sentence boundaries."""
        if len(text) <= max_chars:
            return [text]

        chunks = []
        sentences = text.replace('। ', '।\n').replace('! ', '!\n').replace('? ', '?\n').replace('. ', '.\n').split('\n')
        current = ""

        for s in sentences:
            s = s.strip()
            if not s:
                continue
            if len(current) + len(s) + 1 <= max_chars:
                current = f"{current} {s}".strip()
            else:
                if current:
                    chunks.append(current)
                current = s

        if current:
            chunks.append(current)

        return chunks if chunks else [text[:max_chars]]


# Singleton
sarvam_client = SarvamClient()
