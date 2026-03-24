from fastapi import FastAPI, BackgroundTasks, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import Optional, List
import logging
import sys
import os
import uuid
from datetime import datetime, timedelta
import asyncio
import traceback
import glob
import json
import zipfile
import io
import re

from services.video_generator import VideoGenerator
from services.supabase_client import supabase_client
from services.youtube_uploader import YouTubeUploader
from services.series_manager import series_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management."""
    logger.info("🚀 Hindi YouTube Shorts Generator starting up...")
    # Create temp directory if it doesn't exist
    os.makedirs("/app/backend/temp", exist_ok=True)
    
    # Clean up stale "processing" videos on startup
    try:
        await cleanup_stale_videos()
    except Exception as e:
        logger.warning(f"Stale video cleanup warning: {e}")
    
    yield
    logger.info("Shutting down...")


async def cleanup_stale_videos():
    """Mark videos stuck in 'processing' for more than 15 minutes as failed."""
    try:
        videos = await supabase_client.list_videos()
        cutoff = datetime.utcnow() - timedelta(minutes=15)
        
        for video in videos:
            if video.get('status') == 'processing':
                updated_at = video.get('updated_at', video.get('created_at', ''))
                if updated_at:
                    try:
                        video_time = datetime.fromisoformat(updated_at.replace('Z', '+00:00').replace('+00:00', ''))
                    except Exception:
                        video_time = datetime.utcnow()
                    
                    if video_time < cutoff:
                        await supabase_client.update_video(video['id'], {
                            "status": "failed",
                            "error": "[pipeline] Generation timed out or was interrupted. Please retry.",
                            "updated_at": datetime.utcnow().isoformat()
                        })
                        logger.info(f"🧹 Marked stale video {video['id'][:8]}... as failed")
    except Exception as e:
        logger.warning(f"Stale cleanup error: {e}")


app = FastAPI(
    title="Hindi YouTube Shorts Generator API",
    description="Automated Hindi video generation for YouTube Shorts",
    version="2.0.0",
    lifespan=lifespan
)

# Mount static files for video serving
app.mount("/videos-static", StaticFiles(directory="/app/backend/temp"), name="videos-static")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
video_generator = VideoGenerator()
youtube_uploader = YouTubeUploader()


# Pydantic Models
class VideoRequest(BaseModel):
    topic: str
    voice: Optional[str] = "aditya"


class VideoResponse(BaseModel):
    id: str
    topic: str
    status: str
    message: str
    created_at: str


class VideoStatus(BaseModel):
    id: str
    topic: str
    status: str
    script_hindi: Optional[str] = None
    video_url: Optional[str] = None
    youtube_url: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str


class SeriesRequest(BaseModel):
    name: str
    topic_niche: str
    schedule: Optional[str] = "3_per_week"
    voice: Optional[str] = "aditya"
    custom_prompt: Optional[str] = ""
    video_style: Optional[str] = "faceless"


class SeriesUpdateRequest(BaseModel):
    name: Optional[str] = None
    topic_niche: Optional[str] = None
    schedule: Optional[str] = None
    voice: Optional[str] = None
    custom_prompt: Optional[str] = None
    video_style: Optional[str] = None
    status: Optional[str] = None


# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "Hindi YouTube Shorts Generator API",
        "status": "running",
        "version": "2.0.0"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/suggest-topics")
async def suggest_topics():
    """Use Gemini to suggest 5 trending Hindi YouTube Shorts topics."""
    try:
        import google.genai as genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents="""Suggest 5 trending, viral-worthy topics for Hindi YouTube Shorts. 
            Each topic should be a single word or short phrase (2-3 words max).
            Focus on topics that are: surprising, educational, currently trending in India.
            Mix categories: science, food, history, technology, nature.
            
            Return ONLY a JSON array of 5 strings. Example: ["topic1", "topic2", "topic3", "topic4", "topic5"]
            No explanation, no markdown, just the JSON array."""
        )
        
        import json
        text = response.text.strip()
        if text.startswith('```'):
            text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
        topics = json.loads(text)
        return {"topics": topics[:5]}
    except Exception as e:
        logger.warning(f"Topic suggestion failed: {e}")
        return {"topics": ["Quantum Computing", "Indian Spices", "Mars Colony", "Yoga Science", "Cryptocurrency"]}


@app.post("/api/auto-series")
async def create_auto_series(request: dict, background_tasks: BackgroundTasks):
    """
    Generate an entire video series from a theme.
    Input: {"theme": "Indian Food Origins", "count": 5, "voice": "aditya"}
    AI generates unique topics, then batch-generates videos.
    """
    theme = request.get("theme", "")
    count = min(request.get("count", 5), 10)  # Max 10
    voice = request.get("voice", "aditya")
    
    if not theme:
        raise HTTPException(status_code=400, detail="Theme is required")
    
    try:
        # Use Gemini to generate unique topics for the series
        import google.genai as genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"""Generate {count} unique, specific topics for a YouTube Shorts series about: "{theme}"
            
            Rules:
            - Each topic should be a single word or short phrase (1-3 words)
            - Topics should be different aspects/angles of the theme
            - Make them curiosity-inducing and viral-worthy
            - Each topic should work standalone as a YouTube Short
            
            Return ONLY a JSON array of {count} strings. No explanation.
            Example: ["Topic 1", "Topic 2", "Topic 3"]"""
        )
        
        import json
        text = response.text.strip()
        if text.startswith('```'):
            text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
        topics = json.loads(text)[:count]
        
    except Exception as e:
        logger.warning(f"Auto-series topic generation failed: {e}")
        return {"error": "Failed to generate topics", "detail": str(e)}
    
    # Create videos for each topic
    created_videos = []
    for topic_name in topics:
        try:
            video_id = str(uuid.uuid4())
            video_record = {
                "id": video_id,
                "topic": f"{topic_name} ({theme})",
                "status": "processing",
                "script_hindi": None,
                "video_url": None,
                "error": "step:queued",
                "created_at": datetime.utcnow().isoformat(),
            }
            supabase_client.client.table("videos").insert(video_record).execute()
            
            background_tasks.add_task(generate_video_pipeline, video_id, topic_name, voice)
            created_videos.append({"id": video_id, "topic": topic_name})
        except Exception as e:
            logger.warning(f"Failed to create series video '{topic_name}': {e}")
    
    return {
        "series_theme": theme,
        "total_videos": len(created_videos),
        "videos": created_videos,
        "voice": voice
    }


# Video Generation Endpoints
@app.post("/api/generate-video", response_model=VideoResponse)
async def generate_video(
    request: VideoRequest,
    background_tasks: BackgroundTasks
):
    """Generate a Hindi YouTube Short from a topic."""
    try:
        logger.info(f"📝 Received video generation request for topic: {request.topic}")
        
        # DEDUPLICATION CHECK - only block if a COMPLETED video exists for this topic
        existing_videos = await supabase_client.check_duplicate_topic(request.topic)
        completed_duplicates = [v for v in existing_videos if v.get('status') == 'completed']
        if completed_duplicates:
            logger.warning(f"⚠️ Duplicate topic detected (completed): {request.topic}")
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "Duplicate topic",
                    "message": f"A completed video with this topic already exists (created on {completed_duplicates[0]['created_at']})",
                    "existing_video_id": completed_duplicates[0]['id'],
                    "suggestion": "Please create a unique variation of this topic"
                }
            )
        
        # Create initial record in Supabase
        video_data = {
            "topic": request.topic,
            "status": "processing",
            "error": "step:script",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        result = await supabase_client.create_video(video_data)
        video_id = result["id"]
        
        logger.info(f"✅ Created video record with ID: {video_id}")
        
        # Start video generation in background
        background_tasks.add_task(
            generate_video_pipeline,
            video_id,
            request.topic,
            request.voice or "aditya"
        )
        
        return VideoResponse(
            id=video_id,
            topic=request.topic,
            status="processing",
            message="Video generation started. Check status at /api/videos/{id}",
            created_at=video_data["created_at"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error creating video request: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create video request: {str(e)}"
        )


async def generate_video_pipeline(video_id: str, topic: str, voice: str = "aditya"):
    """Background task for complete video generation pipeline with real-time step tracking."""
    try:
        logger.info(f"🎬 Starting video generation pipeline for ID: {video_id} (voice: {voice})")
        
        # Generate the complete video
        result = await video_generator.generate_complete_video(video_id, topic, voice=voice)
        
        if result["success"]:
            # Convert local path to servable URL
            video_path = result.get("video_url", "")
            if video_path and os.path.exists(video_path):
                filename = os.path.basename(video_path)
                video_url = f"/api/video-file/{filename}"
            else:
                video_url = video_path
            
            # Update Supabase with completion
            update_data = {
                "status": "completed",
                "script_hindi": result.get("script"),
                "video_url": video_url,
                "error": None,
                "updated_at": datetime.utcnow().isoformat()
            }
            await supabase_client.update_video(video_id, update_data)
            logger.info(f"✅ Video generation completed for ID: {video_id}")
        else:
            # Update with detailed error
            error_msg = result.get("error", "Unknown error")
            failed_step = result.get("failed_step", "unknown")
            
            detailed_error = f"[{failed_step}] {error_msg}"
            
            update_data = {
                "status": "failed",
                "error": detailed_error,
                "updated_at": datetime.utcnow().isoformat()
            }
            
            if result.get("script"):
                update_data["script_hindi"] = result["script"]
            
            await supabase_client.update_video(video_id, update_data)
            logger.error(f"❌ Video generation failed for ID: {video_id}: {detailed_error}")
            
    except Exception as e:
        logger.error(f"❌ Pipeline error for video {video_id}: {e}")
        logger.error(traceback.format_exc())
        try:
            await supabase_client.update_video(video_id, {
                "status": "failed",
                "error": f"[pipeline] {str(e)}",
                "updated_at": datetime.utcnow().isoformat()
            })
        except Exception as update_error:
            logger.error(f"Failed to update error status: {update_error}")


@app.get("/api/video-file/{filename}")
async def serve_video_file(filename: str, request: Request):
    """Serve generated video files with range request support for streaming."""
    safe_filename = os.path.basename(filename)
    file_path = os.path.join("/app/backend/temp", safe_filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video file not found")
    
    file_size = os.path.getsize(file_path)
    
    # Handle range requests for video streaming
    range_header = request.headers.get("range")
    if range_header:
        from starlette.responses import StreamingResponse
        
        range_str = range_header.replace("bytes=", "")
        parts = range_str.split("-")
        start = int(parts[0]) if parts[0] else 0
        end = int(parts[1]) if parts[1] else file_size - 1
        
        if start >= file_size:
            raise HTTPException(status_code=416, detail="Range not satisfiable")
        
        end = min(end, file_size - 1)
        content_length = end - start + 1
        
        def iter_file():
            with open(file_path, "rb") as f:
                f.seek(start)
                remaining = content_length
                while remaining > 0:
                    chunk_size = min(8192, remaining)
                    data = f.read(chunk_size)
                    if not data:
                        break
                    remaining -= len(data)
                    yield data
        
        return StreamingResponse(
            iter_file(),
            status_code=206,
            media_type="video/mp4",
            headers={
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(content_length),
                "Cache-Control": "public, max-age=3600",
            }
        )
    
    # Full file response
    return FileResponse(
        file_path,
        media_type="video/mp4",
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Cache-Control": "public, max-age=3600",
        }
    )


@app.get("/api/videos/{video_id}/seo")
async def get_video_seo(video_id: str):
    """Get SEO metadata for a video."""
    try:
        seo_path = os.path.join("/app/backend/temp", f"{video_id}_seo.json")
        if os.path.exists(seo_path):
            with open(seo_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Fallback: generate basic SEO from video data
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        return {
            "topic": video.get("topic", ""),
            "viral_title": f"{video.get('topic', 'Video')} का असली सच! 😱",
            "description": f"Hindi video about {video.get('topic', '')}\n\n⚠️ AI-Generated / एआई-निर्मित",
            "hashtags": ["#Shorts", "#HindiTech", "#Facts", "#ViralShorts"],
            "script": video.get("script_hindi", "")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting SEO data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/videos/{video_id}/download-seo")
async def download_with_seo(video_id: str):
    """Download a ZIP containing the video + SEO metadata text file."""
    from starlette.responses import StreamingResponse
    
    try:
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        if video["status"] != "completed":
            raise HTTPException(status_code=400, detail="Video not completed yet")
        
        # Find the video file
        video_filename = f"{video_id}_final.mp4"
        video_path = os.path.join("/app/backend/temp", video_filename)
        
        if not os.path.exists(video_path):
            raise HTTPException(status_code=404, detail="Video file not found")
        
        # Load SEO data
        seo_path = os.path.join("/app/backend/temp", f"{video_id}_seo.json")
        if os.path.exists(seo_path):
            with open(seo_path, 'r', encoding='utf-8') as f:
                seo_data = json.load(f)
        else:
            seo_data = {
                "topic": video.get("topic", ""),
                "viral_title": f"{video.get('topic', 'Video')} का असली सच! 😱",
                "description": f"Hindi video about {video.get('topic', '')}\n\n⚠️ AI-Generated",
                "hashtags": ["#Shorts", "#HindiTech", "#Facts", "#ViralShorts"],
            }
        
        # Build SEO text file content
        hashtags_str = ' '.join(seo_data.get("hashtags", []))
        seo_text = f"""═══════════════════════════════════════════
🎬 YouTube Shorts SEO Package
═══════════════════════════════════════════

📌 TITLE (paste in YouTube):
{seo_data.get('viral_title', video.get('topic', ''))}

📝 DESCRIPTION (paste in YouTube):
{seo_data.get('description', '')}

{hashtags_str}

⚠️ This video is AI-Generated / एआई-निर्मित

═══════════════════════════════════════════
📜 FULL SCRIPT:
═══════════════════════════════════════════
{seo_data.get('script', video.get('script_hindi', ''))}

═══════════════════════════════════════════
🏷️ HASHTAGS:
{hashtags_str}

📊 TOPIC: {seo_data.get('topic', video.get('topic', ''))}
🗓️ Generated: {video.get('created_at', '')}
"""
        
        # Create ZIP in memory
        zip_buffer = io.BytesIO()
        topic_slug = re.sub(r'[^a-zA-Z0-9]', '_', video.get('topic', 'video'))[:30]
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Add video file
            zf.write(video_path, f"{topic_slug}_short.mp4")
            # Add SEO text file
            zf.writestr(f"{topic_slug}_seo.txt", seo_text)
        
        zip_buffer.seek(0)
        
        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{topic_slug}_seo_package.zip"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating SEO download: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/api/videos")
async def list_videos():
    """List all generated videos."""
    try:
        videos = await supabase_client.list_videos()
        return videos
    except Exception as e:
        logger.error(f"Error listing videos: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list videos: {str(e)}"
        )


@app.get("/api/videos/{video_id}")
async def get_video(video_id: str):
    """Get a specific video by ID."""
    try:
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        return video
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting video: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get video: {str(e)}"
        )


@app.delete("/api/videos/{video_id}")
async def delete_video(video_id: str):
    """Delete a video record and its associated files."""
    try:
        # Get video first to find associated files
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Delete associated files from temp directory
        deleted_files = []
        temp_dir = "/app/backend/temp"
        patterns = [
            f"{video_id}_*.mp4",
            f"{video_id}_*.mp3",
            f"{video_id}_*.wav",
        ]
        
        for pattern in patterns:
            for file_path in glob.glob(os.path.join(temp_dir, pattern)):
                try:
                    os.remove(file_path)
                    deleted_files.append(os.path.basename(file_path))
                    logger.info(f"🗑️ Deleted file: {file_path}")
                except Exception as fe:
                    logger.warning(f"Could not delete {file_path}: {fe}")
        
        # Delete from database
        await supabase_client.delete_video(video_id)
        
        logger.info(f"✅ Deleted video {video_id} and {len(deleted_files)} files")
        
        return {
            "message": "Video deleted successfully",
            "video_id": video_id,
            "deleted_files": deleted_files
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting video: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete video: {str(e)}"
        )


# YouTube OAuth and Upload Endpoints
@app.get("/auth/google")
async def google_auth():
    """Redirect user to Google OAuth consent screen."""
    try:
        auth_url = youtube_uploader.get_auth_url()
        return RedirectResponse(url=auth_url)
    except Exception as e:
        logger.error(f"Error getting auth URL: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get auth URL: {str(e)}"
        )


@app.get("/callback")
async def oauth_callback(code: str, request: Request, state: Optional[str] = None):
    """Handle OAuth callback from Google."""
    try:
        credentials = youtube_uploader.exchange_code_for_tokens(code)
        await supabase_client.store_youtube_credentials(credentials)
        
        origin = request.headers.get('origin') or f"{request.url.scheme}://{request.url.netloc}"
        base_url = origin.rstrip('/')
        
        return RedirectResponse(
            url=f"{base_url}/gallery?auth=success"
        )
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        
        origin = request.headers.get('origin') or f"{request.url.scheme}://{request.url.netloc}"
        base_url = origin.rstrip('/')
        
        return RedirectResponse(
            url=f"{base_url}/gallery?auth=error&message={str(e)}"
        )


@app.post("/api/youtube/upload")
async def upload_to_youtube(
    video_id: str,
    background_tasks: BackgroundTasks
):
    """Upload a video to YouTube as a Short."""
    try:
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        if video["status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail="Video must be completed before uploading"
            )
        
        background_tasks.add_task(
            upload_video_to_youtube,
            video_id,
            video
        )
        
        return {
            "message": "YouTube upload started",
            "video_id": video_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting YouTube upload: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start upload: {str(e)}"
        )


async def upload_video_to_youtube(video_id: str, video: dict):
    """Background task for YouTube upload."""
    try:
        logger.info(f"📤 Starting YouTube upload for video: {video_id}")
        
        credentials = await supabase_client.get_youtube_credentials()
        if not credentials:
            raise Exception("No YouTube credentials found. Please authenticate first.")
        
        youtube_url = await youtube_uploader.upload_video(
            video_path=video["video_url"],
            title=f"Amazing Facts: {video['topic'][:50]}",
            description=f"Hindi video about {video['topic']}\n\n⚠️ This video is AI-Generated / एआई-निर्मित",
            credentials=credentials
        )
        
        await supabase_client.update_video(video_id, {
            "youtube_url": youtube_url,
            "updated_at": datetime.utcnow().isoformat()
        })
        
        logger.info(f"✅ YouTube upload completed: {youtube_url}")
        
    except Exception as e:
        logger.error(f"❌ YouTube upload failed for video {video_id}: {e}")
        logger.error(traceback.format_exc())


# ═══════════════════════════════════════════════════════════════
#  SERIES MANAGEMENT ENDPOINTS
# ═══════════════════════════════════════════════════════════════

@app.post("/api/series")
async def create_series(request: SeriesRequest):
    """Create a new video series."""
    series = series_manager.create_series(
        name=request.name,
        topic_niche=request.topic_niche,
        schedule=request.schedule,
        voice=request.voice,
        custom_prompt=request.custom_prompt,
        video_style=request.video_style,
    )
    return series


@app.get("/api/series")
async def list_series():
    """List all series."""
    return series_manager.list_series()


@app.get("/api/series/stats")
async def get_series_stats():
    """Get overall series statistics."""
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
    """Generate a new video for a series using AI topic selection."""
    series = series_manager.get_series(series_id)
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")

    # Use Gemini to generate a fresh topic within the series niche
    topic = await _generate_series_topic(series)

    # Create video record
    video_id = str(uuid.uuid4())
    video_data = {
        "id": video_id,
        "topic": topic,
        "status": "processing",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    await supabase_client.create_video(video_data)

    # Start generation in background
    background_tasks.add_task(
        _generate_series_video_task, series, video_id, topic
    )

    return {
        "id": video_id,
        "topic": topic,
        "series_id": series_id,
        "series_name": series["name"],
        "status": "processing",
        "message": f"Generating video for series '{series['name']}'"
    }


async def _generate_series_topic(series: dict) -> str:
    """Use Gemini to generate a unique topic for the series niche."""
    try:
        import google.genai as genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

        existing_topics = [v.get("topic", "") for v in series.get("videos_generated", [])]
        existing_str = ", ".join(existing_topics[-10:]) if existing_topics else "none yet"

        prompt = f"""Generate ONE unique, viral-worthy topic for a Hindi YouTube Short.
        
        Series niche: {series['topic_niche']}
        Series name: {series['name']}
        Already covered topics: {existing_str}
        
        {f"Custom instructions: {series['custom_prompt']}" if series.get('custom_prompt') else ""}
        
        Requirements:
        - Must be DIFFERENT from already covered topics
        - Should be interesting and educational
        - 2-4 words maximum
        - Should work well for Hindi/Hinglish content
        
        Return ONLY the topic text, nothing else."""

        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        topic = response.text.strip().strip('"').strip("'")
        logger.info(f"🎯 Generated topic for series '{series['name']}': {topic}")
        return topic
    except Exception as e:
        logger.error(f"Topic generation failed: {e}")
        return f"{series['topic_niche']} Facts"


async def _generate_series_video_task(series: dict, video_id: str, topic: str):
    """Background task to generate a video for a series."""
    try:
        result = await video_generator.generate_video_pipeline(
            video_id=video_id,
            topic=topic,
            voice=series.get("voice", "aditya")
        )
        series_manager.record_video_generated(series["id"], video_id, topic)
        logger.info(f"✅ Series video generated: {topic} for '{series['name']}'")
    except Exception as e:
        logger.error(f"❌ Series video generation failed: {e}")
        try:
            await supabase_client.update_video(video_id, {
                "status": "failed",
                "error": str(e),
                "updated_at": datetime.utcnow().isoformat()
            })
        except Exception:
            pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
