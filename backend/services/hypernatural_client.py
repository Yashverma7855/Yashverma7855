"""Hypernatural.ai API Client — Video generation engine for Logic Lab."""
import os
import logging
import asyncio
import httpx
from typing import Optional, Dict

logger = logging.getLogger(__name__)

HN_BASE = "https://api.hypernatural.ai/api/v1"


class HypernaturalClient:
    """Client for Hypernatural.ai video generation API."""

    def __init__(self):
        self.token = os.getenv("HYPERNATURAL_TOKEN", "")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        logger.info(f"✅ HypernaturalClient initialized (token: {self.token[:12]}...)")

    async def ping(self) -> bool:
        """Test API connectivity."""
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.get(f"{HN_BASE}/ping", headers=self.headers)
                data = r.json()
                ok = data.get("success", False)
                logger.info(f"🏓 Hypernatural ping: {'OK' if ok else 'FAILED'}")
                return ok
        except Exception as e:
            logger.error(f"❌ Hypernatural ping failed: {e}")
            return False

    async def generate_video(self, prompt: str, style: str = "photographic",
                              length: str = "short", resolution: str = "1080p",
                              visibility: str = "unlisted") -> Optional[str]:
        """Submit video generation job. Returns job_id."""
        payload = {
            "prompt": prompt[:5000],
            "render_size": "portrait",
            "image_style": style,
            "intended_length": length,
            "visibility": visibility,
            "resolution": resolution,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(f"{HN_BASE}/videos/generate",
                                      json=payload, headers=self.headers)
                data = r.json()
                if data.get("success"):
                    job_id = data["content"]["job_id"]
                    logger.info(f"🎬 Hypernatural job created: {job_id}")
                    return job_id
                else:
                    logger.error(f"❌ Hypernatural generate failed: {data}")
                    return None
        except Exception as e:
            logger.error(f"❌ Hypernatural generate error: {e}")
            return None

    async def poll_job(self, job_id: str, max_wait: int = 600,
                       poll_interval: int = 8) -> Dict:
        """Poll job until complete. Returns final status dict."""
        logger.info(f"⏳ Polling Hypernatural job {job_id} (max {max_wait}s)...")
        elapsed = 0
        last_phase = ""
        async with httpx.AsyncClient(timeout=20) as client:
            while elapsed < max_wait:
                try:
                    r = await client.get(f"{HN_BASE}/videos/jobs/{job_id}",
                                         headers=self.headers)
                    data = r.json()
                    if not data.get("success"):
                        logger.error(f"❌ Poll error: {data}")
                        return {"status": "failed", "error": str(data)}

                    content = data["content"]
                    status = content.get("status", "unknown")
                    phase = content.get("phase", "")

                    if phase != last_phase:
                        logger.info(f"  📍 Phase: {phase} ({elapsed}s elapsed)")
                        last_phase = phase

                    if status == "complete" or phase == "complete":
                        logger.info(f"✅ Hypernatural video complete! ({elapsed}s)")
                        return {
                            "status": "complete",
                            "video_url": content.get("video_url", ""),
                            "download_url": content.get("download_url", ""),
                            "elapsed": elapsed,
                        }

                    if status == "failed" or content.get("error_message"):
                        err = content.get("error_message", "Unknown error")
                        logger.error(f"❌ Hypernatural job failed: {err}")
                        return {"status": "failed", "error": err}

                except Exception as e:
                    logger.warning(f"⚠️ Poll error (retrying): {e}")

                await asyncio.sleep(poll_interval)
                elapsed += poll_interval

        return {"status": "timeout", "error": f"Job timed out after {max_wait}s"}

    async def download_video(self, download_url: str, output_path: str) -> bool:
        """Download the generated video file."""
        try:
            async with httpx.AsyncClient(timeout=120, follow_redirects=True) as client:
                r = await client.get(download_url)
                if r.status_code == 200:
                    with open(output_path, 'wb') as f:
                        f.write(r.content)
                    size_mb = os.path.getsize(output_path) / 1024 / 1024
                    logger.info(f"✅ Downloaded video: {output_path} ({size_mb:.1f}MB)")
                    return True
                else:
                    logger.error(f"❌ Download failed: HTTP {r.status_code}")
                    return False
        except Exception as e:
            logger.error(f"❌ Download error: {e}")
            return False

    async def list_videos(self) -> Dict:
        """List existing videos and in-progress jobs."""
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.get(f"{HN_BASE}/videos", headers=self.headers)
                data = r.json()
                if data.get("success"):
                    return data["content"]
                return {"videos": [], "in_progress_jobs": []}
        except Exception as e:
            logger.error(f"❌ List videos error: {e}")
            return {"videos": [], "in_progress_jobs": []}

    async def update_video(self, video_id: str, title: str = None,
                            visibility: str = None) -> bool:
        """Update video metadata."""
        payload = {}
        if title: payload["title"] = title
        if visibility: payload["visibility"] = visibility
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.patch(f"{HN_BASE}/videos/{video_id}",
                                        json=payload, headers=self.headers)
                data = r.json()
                return data.get("success", False)
        except Exception as e:
            logger.error(f"❌ Update video error: {e}")
            return False


# Singleton
hypernatural_client = HypernaturalClient()
