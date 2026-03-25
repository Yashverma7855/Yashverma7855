"""Video Orchestrator — The brain of Logic Lab.
Orchestrates: Gemini (script) → Sarvam (voice) → Hypernatural (video) → Audio swap → Final output.
"""
import os
import logging
import asyncio
import uuid
import numpy as np
import wave
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)

TEMP_DIR = "/app/backend/temp"
os.makedirs(TEMP_DIR, exist_ok=True)


class VideoOrchestrator:
    """Orchestrates the complete video creation pipeline."""

    def __init__(self):
        from services.hypernatural_client import hypernatural_client
        from services.sarvam_client import sarvam_client
        self.hn = hypernatural_client
        self.sarvam = sarvam_client
        logger.info("✅ VideoOrchestrator initialized")

    async def create_video(self, video_id: str, topic: str, voice: str = "shubh",
                            series_name: str = "", master_prompt: str = "",
                            on_status=None) -> Dict:
        """Full pipeline: Script → Voice → Video → Audio Swap → Final."""
        logger.info(f"🚀 Starting pipeline for '{topic}' (voice={voice})")

        async def update_status(step, detail=""):
            msg = f"Step {step}: {detail}"
            logger.info(f"  📍 {msg}")
            if on_status:
                await on_status(video_id, step, detail)

        try:
            # ═══ STEP 1: Generate Script via Gemini ═══
            await update_status("1/5", "Generating script with Gemini...")
            script_data = await self._generate_script(topic, series_name, master_prompt)
            if not script_data:
                return {"success": False, "error": "Script generation failed"}

            script_text = script_data["script"]
            captions = script_data.get("captions", [])
            logger.info(f"  📝 Script: {len(script_text)} chars, {len(captions)} captions")

            # ═══ STEP 2: Generate Voice via Sarvam AI ═══
            await update_status("2/5", f"Generating {voice} voice with Sarvam AI...")
            voice_path = os.path.join(TEMP_DIR, f"{video_id}_voice.wav")
            voice_result = await self.sarvam.generate_speech(
                text=script_text, voice=voice, output_path=voice_path
            )
            if not voice_result:
                return {"success": False, "error": "Voice generation failed"}

            voice_duration = self._get_wav_duration(voice_path)
            logger.info(f"  🎤 Voice: {voice_duration:.1f}s")

            # ═══ STEP 3: Generate Video via Hypernatural ═══
            await update_status("3/5", "Generating cinematic video with Hypernatural...")
            hn_prompt = self._build_hn_prompt(topic, script_text, series_name)
            hn_length = "short" if voice_duration <= 45 else "medium"

            job_id = await self.hn.generate_video(
                prompt=hn_prompt,
                style="photographic",
                length=hn_length,
                resolution="1080p",
                visibility="unlisted",
            )
            if not job_id:
                return {"success": False, "error": "Hypernatural video generation failed"}

            # Poll until complete
            result = await self.hn.poll_job(job_id, max_wait=600)
            if result["status"] != "complete":
                return {"success": False, "error": f"Hypernatural: {result.get('error', 'timeout')}"}

            # Download video
            hn_video_path = os.path.join(TEMP_DIR, f"{video_id}_hn_raw.mp4")
            download_url = result.get("download_url", "")
            if not download_url:
                return {"success": False, "error": "No download URL from Hypernatural"}

            downloaded = await self.hn.download_video(download_url, hn_video_path)
            if not downloaded:
                return {"success": False, "error": "Failed to download Hypernatural video"}

            # ═══ STEP 4: Audio Swap — Replace HN audio with Sarvam + BGM ═══
            await update_status("4/5", "Swapping audio — Sarvam voice + Lo-Fi BGM...")
            final_path = os.path.join(TEMP_DIR, f"{video_id}_final.mp4")
            swap_result = await self._swap_audio(
                video_path=hn_video_path,
                voice_path=voice_path,
                output_path=final_path,
                video_id=video_id,
            )
            if not swap_result:
                return {"success": False, "error": "Audio swap failed"}

            # ═══ STEP 5: Finalize ═══
            await update_status("5/5", "Finalizing video...")
            final_size = os.path.getsize(final_path)
            final_duration = self._get_mp4_duration(final_path)

            # Generate SEO metadata
            seo = await self._generate_seo(topic, script_text)

            logger.info(f"✅ Pipeline complete: {final_path} ({final_size/1024/1024:.1f}MB, {final_duration:.1f}s)")

            return {
                "success": True,
                "file_path": final_path,
                "file_size": final_size,
                "duration": final_duration,
                "script": script_text,
                "captions": captions,
                "seo": seo,
                "hypernatural_job_id": job_id,
                "hypernatural_video_url": result.get("video_url", ""),
            }

        except Exception as e:
            logger.error(f"❌ Pipeline failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "error": str(e)}

    async def _generate_script(self, topic: str, series_name: str = "",
                                master_prompt: str = "") -> Optional[Dict]:
        """Generate Hindi/Hinglish script via Gemini."""
        try:
            import google.genai as genai
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

            base_prompt = master_prompt if master_prompt else """
You are a viral YouTube Shorts script writer for Hindi/Hinglish content.
Create a 60-second script that's educational, engaging, and high-retention.
Use the "Hook → Why → How → Payoff" framework.
"""

            prompt = f"""{base_prompt}

{'Series: ' + series_name if series_name else ''}
Topic: {topic}

Write the script in Hinglish (Hindi words in Devanagari, English words in English).
Make it conversational, use curiosity hooks, and end with a mind-blowing fact.

Return ONLY valid JSON:
{{
  "script": "The full narration script (60 seconds when spoken)",
  "captions": ["Caption line 1", "Caption line 2", ...up to 8 lines],
  "visual_cues": ["Scene 1 visual description", "Scene 2...", ...]
}}"""

            response = client.models.generate_content(
                model="gemini-2.5-flash", contents=prompt
            )

            text = response.text.strip()
            # Clean markdown wrapping
            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            if text.endswith("```"):
                text = text[:-3]
            if text.startswith("json"):
                text = text[4:]

            import json
            data = json.loads(text.strip())
            return data

        except Exception as e:
            logger.error(f"❌ Script generation failed: {e}")
            # Fallback: return simple script
            return {
                "script": f"{topic} के बारे में जानिए कुछ amazing facts!",
                "captions": [f"{topic} ke baare mein amazing facts"],
                "visual_cues": [f"Cinematic footage of {topic}"]
            }

    def _build_hn_prompt(self, topic: str, script: str, series_name: str = "") -> str:
        """Build a cinematic prompt for Hypernatural."""
        return f"""Create a cinematic, documentary-style YouTube Short video about: {topic}

Style: Cinematic documentary with dramatic lighting, professional color grading.
Mood: Engaging, educational, visually stunning.
Pacing: Dynamic — mix close-ups, wide shots, and transitions.
{'Series: ' + series_name if series_name else ''}

Script outline for visual matching:
{script[:2000]}

IMPORTANT: Create stunning visuals that match this educational content.
Use cinematic transitions between scenes. Portrait 9:16 format for YouTube Shorts."""

    async def _swap_audio(self, video_path: str, voice_path: str,
                           output_path: str, video_id: str) -> bool:
        """Strip Hypernatural audio, replace with Sarvam voice + auto-ducking BGM."""
        try:
            from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip
            from services.music_generator import generate_ambient_track

            # Load video (strip existing audio)
            video = VideoFileClip(video_path)
            video_dur = video.duration
            logger.info(f"  🎬 HN video: {video_dur:.1f}s")

            # Load voice
            voice = AudioFileClip(voice_path)
            voice_dur = voice.duration
            logger.info(f"  🎤 Voice: {voice_dur:.1f}s")

            # Target duration = voice duration (we'll trim video to match)
            target_dur = min(voice_dur, video_dur, 62.0)

            if video_dur > target_dur:
                video = video.subclipped(0, target_dur)
            if voice_dur > target_dur:
                voice = voice.subclipped(0, target_dur)

            # Generate BGM with auto-ducking
            bgm_path = os.path.join(TEMP_DIR, f"{video_id}_bgm.wav")
            generate_ambient_track(target_dur, style="lofi", output_path=bgm_path)
            bgm = AudioFileClip(bgm_path)
            if bgm.duration > target_dur:
                bgm = bgm.subclipped(0, target_dur)

            # Auto-duck BGM based on voice activity
            ducked_bgm = self._apply_auto_duck(bgm, voice, voice_path, target_dur)

            # Mix voice + ducked BGM
            mixed = CompositeAudioClip([voice, ducked_bgm])

            # Replace video audio
            final = video.with_audio(mixed)

            # Export
            final.write_videofile(
                output_path, codec='libx264', audio_codec='aac',
                preset='medium', threads=2, logger=None,
                ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                               '-crf', '23']
            )

            # Cleanup temp files
            for f in [video_path, bgm_path]:
                try: os.remove(f)
                except: pass

            return True

        except Exception as e:
            logger.error(f"❌ Audio swap failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _apply_auto_duck(self, bgm_clip, voice_clip, voice_path: str,
                          duration: float):
        """Apply auto-ducking: BGM 10-15% during voice, 40% during silence."""
        from moviepy.audio.fx import MultiplyVolume
        try:
            # Analyze voice for speech/silence detection
            voice_envelope = self._analyze_voice_envelope(voice_path, duration)

            # Create volume function
            def volume_func(get_frame, t):
                # Get voice activity at this time
                idx = min(int(t * 100), len(voice_envelope) - 1)  # 100 samples/sec
                if idx < 0: idx = 0
                voice_active = voice_envelope[idx] if idx < len(voice_envelope) else 0

                # Smooth ducking: 0.12 when voice active, 0.40 when silent
                if voice_active > 0.05:
                    vol = 0.12  # Duck to 12%
                else:
                    vol = 0.35  # Rise to 35%

                frame = get_frame(t)
                return frame * vol

            # Apply volume envelope
            ducked = bgm_clip.transform(volume_func, keep_duration=True)
            return ducked

        except Exception as e:
            logger.warning(f"⚠️ Auto-duck failed, using flat volume: {e}")
            return bgm_clip.with_effects([MultiplyVolume(factor=0.15)])

    def _analyze_voice_envelope(self, voice_path: str, duration: float) -> list:
        """Analyze voice WAV to detect speech vs silence (100 samples/sec)."""
        try:
            with wave.open(voice_path, 'rb') as wf:
                sr = wf.getframerate()
                n_frames = wf.getnframes()
                raw = wf.readframes(n_frames)
                sw = wf.getsampwidth()

            if sw == 2:
                samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            elif sw == 1:
                samples = np.frombuffer(raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0
            else:
                samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

            # Compute RMS envelope at 100 Hz
            window_size = sr // 100  # 100 samples per second
            n_windows = int(duration * 100)
            envelope = []

            for i in range(n_windows):
                start = i * window_size
                end = min(start + window_size, len(samples))
                if start >= len(samples):
                    envelope.append(0.0)
                else:
                    chunk = samples[start:end]
                    rms = np.sqrt(np.mean(chunk ** 2))
                    envelope.append(float(rms))

            return envelope

        except Exception as e:
            logger.warning(f"Voice analysis failed: {e}")
            return [0.1] * int(duration * 100)

    async def _generate_seo(self, topic: str, script: str) -> Dict:
        """Generate SEO metadata for YouTube."""
        try:
            import google.genai as genai
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

            prompt = f"""Generate YouTube SEO metadata for this Hindi Short:
Topic: {topic}
Script excerpt: {script[:500]}

Return ONLY valid JSON:
{{
  "title": "Viral Hindi title with emoji (max 60 chars)",
  "description": "YouTube description with #shorts hashtag and relevant keywords",
  "tags": ["tag1", "tag2", ...up to 10 tags],
  "hashtags": ["#shorts", "#hindi", ...up to 5]
}}"""
            response = client.models.generate_content(
                model="gemini-2.5-flash", contents=prompt
            )
            text = response.text.strip()
            if text.startswith("```"): text = text.split("\n", 1)[1]
            if text.endswith("```"): text = text[:-3]
            if text.startswith("json"): text = text[4:]
            import json
            return json.loads(text.strip())
        except Exception as e:
            logger.error(f"SEO generation failed: {e}")
            return {
                "title": f"{topic} | Amazing Facts #shorts",
                "description": f"{topic} ke baare mein jaaniye! #shorts #hindi #facts",
                "tags": [topic, "hindi", "shorts", "facts"],
                "hashtags": ["#shorts", "#hindi"]
            }

    def _get_wav_duration(self, path: str) -> float:
        """Get WAV file duration in seconds."""
        try:
            with wave.open(path, 'rb') as wf:
                return wf.getnframes() / wf.getframerate()
        except:
            return 0.0

    def _get_mp4_duration(self, path: str) -> float:
        """Get MP4 file duration."""
        try:
            from moviepy import VideoFileClip
            clip = VideoFileClip(path)
            dur = clip.duration
            clip.close()
            return dur
        except:
            return 0.0


# Singleton
video_orchestrator = VideoOrchestrator()
