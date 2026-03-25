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
        """Strip Hypernatural audio, replace with Sarvam voice + auto-ducking BGM.
        Uses ffmpeg directly for reliability."""
        import subprocess
        try:
            from services.music_generator import generate_ambient_track

            # Get video duration via ffprobe
            video_dur = self._get_mp4_duration(video_path)
            voice_dur = self._get_wav_duration(voice_path)
            logger.info(f"  🎬 HN video: {video_dur:.1f}s")
            logger.info(f"  🎤 Voice: {voice_dur:.1f}s")

            target_dur = min(voice_dur, video_dur, 62.0)
            logger.info(f"  🎯 Target duration: {target_dur:.1f}s")

            # Generate BGM
            bgm_path = os.path.join(TEMP_DIR, f"{video_id}_bgm.wav")
            generate_ambient_track(target_dur, style="lofi", output_path=bgm_path)
            logger.info(f"  🎵 BGM generated: {bgm_path}")

            # Apply auto-ducking to BGM using numpy
            ducked_bgm_path = os.path.join(TEMP_DIR, f"{video_id}_bgm_ducked.wav")
            self._apply_auto_duck_numpy(voice_path, bgm_path, ducked_bgm_path, target_dur)
            logger.info(f"  🔊 Auto-ducked BGM ready")

            # Mix voice + ducked BGM into single audio using ffmpeg
            mixed_audio_path = os.path.join(TEMP_DIR, f"{video_id}_mixed.wav")
            mix_cmd = [
                'ffmpeg', '-y',
                '-i', voice_path,
                '-i', ducked_bgm_path,
                '-filter_complex', f'[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=2[aout]',
                '-map', '[aout]',
                '-t', str(target_dur),
                mixed_audio_path
            ]
            result = subprocess.run(mix_cmd, capture_output=True, text=True, timeout=60)
            if result.returncode != 0:
                logger.warning(f"⚠️ Audio mix warning: {result.stderr[-200:]}")
                # Fallback: use voice only
                mixed_audio_path = voice_path
            logger.info(f"  🎧 Mixed audio ready")

            # Final merge: video (no original audio) + mixed audio using ffmpeg
            merge_cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-i', mixed_audio_path,
                '-t', str(target_dur),
                '-map', '0:v',       # Video from input 0
                '-map', '1:a',       # Audio from input 1 (mixed)
                '-c:v', 'libx264',
                '-preset', 'medium',
                '-crf', '23',
                '-pix_fmt', 'yuv420p',
                '-c:a', 'aac',
                '-b:a', '192k',
                '-movflags', '+faststart',
                '-shortest',
                output_path
            ]
            result = subprocess.run(merge_cmd, capture_output=True, text=True, timeout=120)
            if result.returncode != 0:
                logger.error(f"❌ ffmpeg merge failed: {result.stderr[-300:]}")
                return False

            final_size = os.path.getsize(output_path)
            logger.info(f"  ✅ Final video: {output_path} ({final_size/1024/1024:.1f}MB)")

            # Cleanup temp files
            for f in [video_path, bgm_path, ducked_bgm_path, mixed_audio_path]:
                try:
                    if f != voice_path:  # Keep voice for reference
                        os.remove(f)
                except:
                    pass

            return True

        except Exception as e:
            logger.error(f"❌ Audio swap failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _apply_auto_duck_numpy(self, voice_path: str, bgm_path: str,
                                output_path: str, target_dur: float):
        """Apply auto-ducking to BGM based on voice activity using numpy.
        BGM volume: ~12% during speech, ~35% during silence, with smooth transitions."""
        try:
            # Read voice WAV
            with wave.open(voice_path, 'rb') as wf:
                v_sr = wf.getframerate()
                v_sw = wf.getsampwidth()
                v_ch = wf.getnchannels()
                v_raw = wf.readframes(wf.getnframes())

            if v_sw == 2:
                voice_samples = np.frombuffer(v_raw, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                voice_samples = np.frombuffer(v_raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

            if v_ch > 1:
                voice_samples = voice_samples[::v_ch]  # Take first channel

            # Read BGM WAV
            with wave.open(bgm_path, 'rb') as wf:
                b_sr = wf.getframerate()
                b_sw = wf.getsampwidth()
                b_ch = wf.getnchannels()
                b_raw = wf.readframes(wf.getnframes())

            if b_sw == 2:
                bgm_samples = np.frombuffer(b_raw, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                bgm_samples = np.frombuffer(b_raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

            if b_ch > 1:
                bgm_samples = bgm_samples[::b_ch]

            # Resample voice envelope to BGM sample rate if needed
            target_samples = int(target_dur * b_sr)
            bgm_samples = bgm_samples[:target_samples]

            # Compute voice RMS envelope at ~50Hz for ducking
            window = b_sr // 50  # 50 windows per second
            n_windows = len(bgm_samples) // window

            # Map voice to BGM timeline
            voice_resampled = np.interp(
                np.linspace(0, len(voice_samples), len(bgm_samples)),
                np.arange(len(voice_samples)),
                np.abs(voice_samples)
            )

            # Compute smoothed voice activity envelope
            envelope = np.zeros(len(bgm_samples))
            for i in range(n_windows):
                start = i * window
                end = min(start + window, len(voice_resampled))
                rms = np.sqrt(np.mean(voice_resampled[start:end] ** 2))
                envelope[start:end] = rms

            # Smooth the envelope with a moving average (300ms window)
            smooth_win = int(0.3 * b_sr)
            if smooth_win > 1:
                kernel = np.ones(smooth_win) / smooth_win
                envelope = np.convolve(envelope, kernel, mode='same')

            # Compute volume: 0.12 when voice active, 0.35 when silent
            threshold = 0.03
            volume = np.where(envelope > threshold, 0.12, 0.35)

            # Smooth volume transitions (100ms ramp)
            ramp_win = int(0.1 * b_sr)
            if ramp_win > 1:
                kernel = np.ones(ramp_win) / ramp_win
                volume = np.convolve(volume, kernel, mode='same')

            # Apply volume to BGM
            ducked = (bgm_samples * volume).astype(np.float32)

            # Clip and convert back to int16
            ducked = np.clip(ducked, -1.0, 1.0)
            ducked_int16 = (ducked * 32767).astype(np.int16)

            # Write output WAV
            with wave.open(output_path, 'wb') as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(b_sr)
                out.writeframes(ducked_int16.tobytes())

        except Exception as e:
            logger.warning(f"⚠️ Auto-duck failed, using flat volume: {e}")
            import shutil
            # Fallback: just copy BGM with reduced volume
            with wave.open(bgm_path, 'rb') as wf:
                sr = wf.getframerate()
                raw = wf.readframes(wf.getnframes())
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            reduced = (samples * 0.15 * 32767).astype(np.int16)
            with wave.open(output_path, 'wb') as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(sr)
                out.writeframes(reduced.tobytes())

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
