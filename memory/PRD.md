# Solo YouTube Automation Agent (Hindi) - Product Requirements

## Overview
AI-powered Hindi YouTube Shorts generator that creates 60-second animated videos from a single topic input.

## Architecture
- **Frontend**: Next.js on port 3000 (Glassmorphic UI with starfield background)
- **Backend**: FastAPI on port 8001 (AI orchestration pipeline)
- **Database**: Supabase (PostgreSQL)
- **Video Processing**: MoviePy (local rendering)

## AI Services
1. **Gemini 3.1 Flash Lite** - Hindi script generation
2. **ElevenLabs** - Hindi voiceover synthesis (paid subscription)
3. **fal.ai Luma Ray 2** - Video clip generation (paid subscription)
4. **MoviePy** - Video assembly with watermark

## Key Features
- Topic-to-video pipeline (Script → Voice → Video → Assembly)
- Glassmorphic futuristic UI with animated stepper
- 3D tilt-hover video gallery with inline preview player
- Exponential Backoff retry for fal.ai (5s → 10s → 20s)
- Graceful Degradation (assembles with available clips even if some fail)
- YouTube OAuth upload with AI-Generated disclosure
- Supabase-backed video history and metadata
- Estimated Revenue badge on completed videos

## API Endpoints
- `POST /api/generate-video` - Start video generation
- `GET /api/videos` - List all videos
- `GET /api/videos/{id}` - Get video status
- `GET /auth/google` - YouTube OAuth flow
- `POST /api/youtube/upload` - Upload to YouTube
