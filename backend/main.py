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
from datetime import datetime
import asyncio
import traceback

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
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Hindi YouTube Shorts Generator API",
    description="Automated Hindi video generation for YouTube Shorts",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files for video serving
app.mount("/videos-static", StaticFiles(directory="/app/backend/temp"), name="videos-static")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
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
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


# Video Generation Endpoints
@app.post("/api/generate-video", response_model=VideoResponse)
async def generate_video(
    request: VideoRequest,
    background_tasks: BackgroundTasks
):
    """
    Generate a Hindi YouTube Short from a topic.
    
    Process:
    1. Check for duplicate topics
    2. Generate script with Gemini 3.1 Flash
    3. Generate voiceover with ElevenLabs
    4. Generate 6x 5-second videos with fal.ai Luma Ray 2
    5. Assemble final video with MoviePy (Hindi watermark)
    6. Auto-cleanup temporary files
    7. Store metadata in Supabase
    """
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
            request.topic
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


async def generate_video_pipeline(video_id: str, topic: str):
    """
    Background task for complete video generation pipeline.
    Now stores detailed error information in error column.
    """
    try:
        logger.info(f"🎬 Starting video generation pipeline for ID: {video_id}")
        
        # Generate the complete video
        result = await video_generator.generate_complete_video(video_id, topic)
        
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
                "updated_at": datetime.utcnow().isoformat()
            }
            await supabase_client.update_video(video_id, update_data)
            logger.info(f"✅ Video generation completed for ID: {video_id}")
        else:
            # Update with detailed error - include step and service info
            error_msg = result.get("error", "Unknown error")
            failed_step = result.get("failed_step", "unknown")
            
            # Create detailed error message
            detailed_error = f"[{failed_step}] {error_msg}"
            
            update_data = {
                "status": "failed",
                "error": detailed_error,
                "updated_at": datetime.utcnow().isoformat()
            }
            
            # Save script if it was generated before failure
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
    # Sanitize filename to prevent directory traversal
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



@app.get("/api/videos", response_model=List[VideoStatus])
async def list_videos():
    """
    List all generated videos.
    """
    try:
        videos = await supabase_client.list_videos()
        return videos
    except Exception as e:
        logger.error(f"Error listing videos: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list videos: {str(e)}"
        )


@app.get("/api/videos/{video_id}", response_model=VideoStatus)
async def get_video(video_id: str):
    """
    Get a specific video by ID.
    """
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


# YouTube OAuth and Upload Endpoints
@app.get("/auth/google")
async def google_auth():
    """
    Redirect user to Google OAuth consent screen.
    """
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
    """
    Handle OAuth callback from Google.
    """
    try:
        credentials = youtube_uploader.exchange_code_for_tokens(code)
        # Store credentials in Supabase
        await supabase_client.store_youtube_credentials(credentials)
        
        # Get origin from request for dynamic redirect
        origin = request.headers.get('origin') or f"{request.url.scheme}://{request.url.netloc}"
        base_url = origin.rstrip('/')
        
        # Redirect to gallery page with success message
        return RedirectResponse(
            url=f"{base_url}/gallery?auth=success"
        )
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        
        # Get origin from request for dynamic redirect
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
    """
    Upload a video to YouTube as a Short.
    """
    try:
        # Get video from Supabase
        video = await supabase_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        if video["status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail="Video must be completed before uploading"
            )
        
        # Start upload in background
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
    """
    Background task for YouTube upload.
    """
    try:
        logger.info(f"📤 Starting YouTube upload for video: {video_id}")
        
        # Get stored credentials
        credentials = await supabase_client.get_youtube_credentials()
        if not credentials:
            raise Exception("No YouTube credentials found. Please authenticate first.")
        
        # Upload to YouTube
        youtube_url = await youtube_uploader.upload_video(
            video_path=video["video_url"],
            title=f"Amazing Facts: {video['topic'][:50]}",
            description=f"Hindi video about {video['topic']}\n\n⚠️ This video is AI-Generated / एआई-निर्मित",
            credentials=credentials
        )
        
        # Update Supabase with YouTube URL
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