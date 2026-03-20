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
        # Clean markdown if present
        if text.startswith('```'):
            text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
        topics = json.loads(text)
        return {"topics": topics[:5]}
    except Exception as e:
        logger.warning(f"Topic suggestion failed: {e}")
        return {"topics": ["Quantum Computing", "Indian Spices", "Mars Colony", "Yoga Science", "Cryptocurrency"]}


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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
