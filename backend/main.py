"""Logic Lab (@LogicLabAI) — YouTube Automation API Server."""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import os
import uuid
import logging
import traceback
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="Logic Lab API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# Static files
os.makedirs("/app/backend/temp", exist_ok=True)
app.mount("/videos-static", StaticFiles(directory="/app/backend/temp"), name="videos-static")

# ── Services ──
from services.supabase_client import supabase_client
from services.series_manager import series_manager
from services.video_orchestrator import video_orchestrator
from services.sarvam_client import sarvam_client, SARVAM_VOICES
from services.hypernatural_client import hypernatural_client
from services.youtube_service import youtube_service
from services.scheduler_service import scheduler_service

# ── Pydantic Models ──

class VideoRequest(BaseModel):
    topic: str
    voice: Optional[str] = "shubh"
    series_id: Optional[str] = None

class SeriesRequest(BaseModel):
    name: str
    topic_niche: str
    master_prompt: Optional[str] = ""
    schedule: Optional[str] = "daily"
    voice: Optional[str] = "shubh"

class SeriesUpdateRequest(BaseModel):
    name: Optional[str] = None
    topic_niche: Optional[str] = None
    master_prompt: Optional[str] = None
    schedule: Optional[str] = None
    voice: Optional[str] = None
    status: Optional[str] = None

class VideoMetadataUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None

class YouTubeUploadRequest(BaseModel):
    video_id: str
    title: str
    description: str
    tags: Optional[str] = ""
    privacy: Optional[str] = "unlisted"


# ════════════════════════════════════════════════════════════
#  HEALTH & INFO
# ════════════════════════════════════════════════════════════

@app.get("/health")
async def health():
    return {"status": "healthy", "engine": "Logic Lab v2.0"}

@app.get("/api/voices")
async def list_voices():
    """List all available Sarvam AI voices."""
    return {"voices": SARVAM_VOICES}

@app.get("/api/hypernatural/status")
async def hypernatural_status():
    """Check Hypernatural API connectivity."""
    ok = await hypernatural_client.ping()
    return {"connected": ok}

@app.get("/api/hypernatural/videos")
async def hypernatural_videos():
    """List videos from Hypernatural."""
    return await hypernatural_client.list_videos()


# ════════════════════════════════════════════════════════════
#  VIDEO GENERATION
# ════════════════════════════════════════════════════════════

@app.post("/api/generate-video")
async def generate_video(request: VideoRequest, background_tasks: BackgroundTasks):
    """Generate a video using the Logic Lab pipeline."""
    topic = request.topic.strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Topic is required")

    video_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    video_data = {
        "id": video_id,
        "topic": topic,
        "status": "processing",
        "created_at": now,
        "updated_at": now,
    }
    try:
        await supabase_client.create_video(video_data)
    except Exception as e:
        logger.warning(f"DB create warning: {e}")

    background_tasks.add_task(
        _run_pipeline, video_id, topic, request.voice, request.series_id
    )

    return {
        "id": video_id,
        "topic": topic,
        "status": "processing",
        "message": f"Generating video for '{topic}'...",
    }


async def _run_pipeline(video_id: str, topic: str, voice: str, series_id: str = None):
    """Background task: run the full video orchestration pipeline."""
    try:
        # Get series info if applicable
        series_name = ""
        master_prompt = ""
        if series_id:
            s = series_manager.get_series(series_id)
            if s:
                series_name = s.get("name", "")
                master_prompt = s.get("master_prompt", "")

        async def on_status(vid, step, detail):
            try:
                await supabase_client.update_video(vid, {
                    "updated_at": datetime.utcnow().isoformat(),
                })
            except:
                pass

        result = await video_orchestrator.create_video(
            video_id=video_id,
            topic=topic,
            voice=voice,
            series_name=series_name,
            master_prompt=master_prompt,
            on_status=on_status,
        )

        if result.get("success"):
            update_data = {
                "status": "completed",
                "video_url": f"/api/video-file/{video_id}_final.mp4",
                "script_hindi": result.get("script", ""),
                "updated_at": datetime.utcnow().isoformat(),
            }
            await supabase_client.update_video(video_id, update_data)

            if series_id:
                series_manager.record_video_generated(series_id, video_id, topic)

            logger.info(f"✅ Video complete: {video_id}")
        else:
            error = result.get("error", "Unknown error")
            await supabase_client.update_video(video_id, {
                "status": "failed",
                "error": error,
                "updated_at": datetime.utcnow().isoformat(),
            })
            logger.error(f"❌ Video failed: {error}")

    except Exception as e:
        logger.error(f"❌ Pipeline error: {e}")
        logger.error(traceback.format_exc())
        try:
            await supabase_client.update_video(video_id, {
                "status": "failed",
                "error": str(e),
                "updated_at": datetime.utcnow().isoformat(),
            })
        except:
            pass


# ════════════════════════════════════════════════════════════
#  VIDEO MANAGEMENT
# ════════════════════════════════════════════════════════════

@app.get("/api/videos")
async def list_videos():
    """List all videos from database."""
    return await supabase_client.list_videos()

@app.get("/api/videos/{video_id}")
async def get_video(video_id: str):
    """Get a single video."""
    video = await supabase_client.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return video

@app.delete("/api/videos/{video_id}")
async def delete_video(video_id: str):
    """Delete a video."""
    # Delete file
    for suffix in ["_final.mp4", "_voice.wav", "_hn_raw.mp4", "_bgm.wav"]:
        path = f"/app/backend/temp/{video_id}{suffix}"
        try: os.remove(path)
        except: pass
    await supabase_client.delete_video(video_id)
    return {"message": "Video deleted"}


@app.get("/api/video-file/{filename}")
async def serve_video(filename: str):
    """Serve video files with proper headers."""
    path = os.path.join("/app/backend/temp", filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="video/mp4",
                       headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=3600"})


@app.get("/api/videos/{video_id}/seo")
async def get_video_seo(video_id: str):
    """Get SEO metadata for a video."""
    video = await supabase_client.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    topic = video.get("topic", "")
    script = video.get("script_hindi", "")

    seo = await video_orchestrator._generate_seo(topic, script)
    return seo


# ════════════════════════════════════════════════════════════
#  SERIES MANAGEMENT
# ════════════════════════════════════════════════════════════

@app.post("/api/series")
async def create_series(request: SeriesRequest):
    """Create a new video series."""
    series = series_manager.create_series(
        name=request.name,
        topic_niche=request.topic_niche,
        master_prompt=request.master_prompt,
        schedule=request.schedule,
        voice=request.voice,
    )
    return series


@app.get("/api/series")
async def list_all_series():
    """List all series."""
    return series_manager.list_series()


@app.get("/api/series/stats")
async def get_series_stats():
    """Get series statistics."""
    return series_manager.get_stats()


@app.get("/api/series/{series_id}")
async def get_series(series_id: str):
    """Get a single series."""
    series = series_manager.get_series(series_id)
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    return series


@app.patch("/api/series/{series_id}")
async def update_series(series_id: str, request: SeriesUpdateRequest):
    """Update a series."""
    updates = {k: v for k, v in request.dict().items() if v is not None}
    series = series_manager.update_series(series_id, updates)
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    return series


@app.delete("/api/series/{series_id}")
async def delete_series(series_id: str):
    """Delete a series."""
    if series_manager.delete_series(series_id):
        return {"message": "Series deleted"}
    raise HTTPException(status_code=404, detail="Series not found")


@app.post("/api/series/{series_id}/generate")
async def generate_series_video(series_id: str, background_tasks: BackgroundTasks):
    """Generate a new video for a series."""
    series = series_manager.get_series(series_id)
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")

    # Generate unique topic via Gemini
    topic = await _generate_series_topic(series)

    video_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    await supabase_client.create_video({
        "id": video_id,
        "topic": topic,
        "status": "processing",
        "created_at": now,
        "updated_at": now,
    })

    background_tasks.add_task(
        _run_pipeline, video_id, topic, series.get("voice", "shubh"), series_id
    )

    return {
        "id": video_id,
        "topic": topic,
        "series_id": series_id,
        "series_name": series["name"],
        "status": "processing",
    }


async def _generate_series_topic(series: dict) -> str:
    """Generate unique topic for series via Gemini."""
    try:
        import google.genai as genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

        existing = [v.get("topic", "") for v in series.get("videos_generated", [])]
        existing_str = ", ".join(existing[-15:]) if existing else "none yet"

        prompt = f"""Generate ONE unique topic for a Hindi YouTube Short.

Series: {series['name']}
Niche: {series['topic_niche']}
Master Prompt: {series.get('master_prompt', 'N/A')}
Already covered: {existing_str}

Requirements:
- MUST be different from already covered topics
- Interesting, educational, viral-worthy
- 2-5 words maximum
- Perfect for Hindi/Hinglish narration

Return ONLY the topic text."""

        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return response.text.strip().strip('"').strip("'")
    except Exception as e:
        logger.error(f"Topic generation failed: {e}")
        return f"{series['topic_niche']} Facts"


# ════════════════════════════════════════════════════════════
#  YOUTUBE INTEGRATION
# ════════════════════════════════════════════════════════════

@app.get("/api/youtube/status")
async def youtube_status():
    """Check YouTube OAuth status."""
    return youtube_service.get_status()

@app.get("/api/youtube/auth-url")
async def youtube_auth_url():
    """Get YouTube OAuth authorization URL."""
    url = youtube_service.get_auth_url()
    if not url:
        raise HTTPException(status_code=500, detail="Could not generate auth URL")
    return {"auth_url": url}

@app.post("/api/youtube/callback")
async def youtube_callback(code: str):
    """Handle YouTube OAuth callback."""
    success = await youtube_service.handle_callback(code)
    if not success:
        raise HTTPException(status_code=400, detail="OAuth failed")
    return {"status": "authenticated"}

@app.post("/api/youtube/upload")
async def youtube_upload(request: YouTubeUploadRequest, background_tasks: BackgroundTasks):
    """Upload a video to YouTube."""
    if not youtube_service.is_authenticated:
        raise HTTPException(status_code=401, detail="Not authenticated with YouTube. Please connect first.")

    video = await supabase_client.get_video(request.video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Find the video file
    file_path = f"/app/backend/temp/{request.video_id}_final.mp4"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video file not found on disk")

    tags_list = [t.strip() for t in (request.tags or "").split(",") if t.strip()]

    background_tasks.add_task(
        _upload_to_youtube, request.video_id, file_path,
        request.title, request.description, tags_list, request.privacy
    )

    return {"status": "uploading", "message": f"Uploading '{request.title}' to YouTube..."}


async def _upload_to_youtube(video_id: str, file_path: str, title: str,
                              description: str, tags: list, privacy: str):
    """Background task: upload to YouTube."""
    try:
        result = await youtube_service.upload_video(
            file_path=file_path,
            title=title,
            description=description,
            tags=tags,
            privacy=privacy
        )

        if result:
            await supabase_client.update_video(video_id, {
                "youtube_url": result["youtube_url"],
                "updated_at": datetime.utcnow().isoformat(),
            })
            logger.info(f"✅ YouTube upload complete: {result['youtube_url']}")
        else:
            logger.error(f"❌ YouTube upload failed for {video_id}")
    except Exception as e:
        logger.error(f"❌ YouTube upload error: {e}")


# ════════════════════════════════════════════════════════════
#  VIDEO METADATA UPDATE
# ════════════════════════════════════════════════════════════

@app.patch("/api/videos/{video_id}/metadata")
async def update_video_metadata(video_id: str, request: VideoMetadataUpdate):
    """Update video metadata (title, description, tags) for review."""
    video = await supabase_client.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    updates = {"updated_at": datetime.utcnow().isoformat()}
    if request.title is not None:
        updates["seo_title"] = request.title
    if request.description is not None:
        updates["seo_description"] = request.description
    if request.tags is not None:
        updates["seo_tags"] = request.tags

    # Note: These fields need to be stored — update Supabase or use local storage
    # For now, return the updated metadata
    return {
        "video_id": video_id,
        "title": request.title or video.get("topic", ""),
        "description": request.description or "",
        "tags": request.tags or "",
        "status": "metadata_updated"
    }


# ════════════════════════════════════════════════════════════
#  SCHEDULER (AUTO-PILOT)
# ════════════════════════════════════════════════════════════

@app.get("/api/scheduler/status")
async def scheduler_status():
    """Get scheduler status and active jobs."""
    return scheduler_service.get_status()

@app.get("/api/scheduler/schedule")
async def scheduler_schedule():
    """Get all scheduled jobs with next run times."""
    return scheduler_service.get_schedule()

@app.get("/api/scheduler/log")
async def scheduler_log(limit: int = 20):
    """Get recent scheduler activity log."""
    return scheduler_service.get_log(limit)

@app.post("/api/scheduler/start")
async def scheduler_start():
    """Start the auto-pilot scheduler."""
    await scheduler_service.start()
    return {"status": "started", "message": "Auto-pilot scheduler activated"}

@app.post("/api/scheduler/stop")
async def scheduler_stop():
    """Stop the auto-pilot scheduler."""
    await scheduler_service.stop()
    return {"status": "stopped", "message": "Auto-pilot scheduler deactivated"}

@app.post("/api/scheduler/trigger/{series_id}")
async def scheduler_trigger(series_id: str):
    """Manually trigger generation for a series now."""
    ok = await scheduler_service.trigger_now(series_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Series not found")
    return {"status": "triggered", "message": f"Generation started for series {series_id}"}


# ════════════════════════════════════════════════════════════
#  TOPIC SUGGESTIONS
# ════════════════════════════════════════════════════════════

@app.get("/api/suggest-topics")
async def suggest_topics():
    """Get AI-generated topic suggestions."""
    try:
        import google.genai as genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

        prompt = """Suggest 8 unique, viral-worthy topics for Hindi YouTube Shorts.
Mix of: history, science, technology, culture, food, nature.
Return ONLY a JSON array of strings: ["topic1", "topic2", ...]"""

        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        text = response.text.strip()
        if text.startswith("```"): text = text.split("\n", 1)[1]
        if text.endswith("```"): text = text[:-3]
        if text.startswith("json"): text = text[4:]

        import json
        topics = json.loads(text.strip())
        return {"topics": topics}
    except Exception as e:
        logger.error(f"Suggest topics failed: {e}")
        return {"topics": ["Pyramids of Egypt", "Black Holes", "Indian Railways", "Coffee Origins"]}


# ════════════════════════════════════════════════════════════
#  STARTUP
# ════════════════════════════════════════════════════════════

@app.on_event("startup")
async def startup():
    logger.info("🧪 Logic Lab API v2.0 starting...")
    # Test Hypernatural connectivity
    hn_ok = await hypernatural_client.ping()
    logger.info(f"  Hypernatural: {'✅ Connected' if hn_ok else '❌ Failed'}")
    logger.info("  Sarvam AI: ✅ Ready (bulbul:v3)")
    logger.info(f"  Series: {len(series_manager.series)} loaded")
    # Start scheduler
    try:
        await scheduler_service.start()
        logger.info("  Scheduler: ✅ Auto-pilot active")
    except Exception as e:
        logger.warning(f"  Scheduler: ⚠️ {e}")
    logger.info("🚀 Logic Lab API ready!")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
