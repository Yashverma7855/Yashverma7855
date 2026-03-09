# Hindi YouTube Shorts Generator - Backend

FastAPI backend for automated Hindi video generation.

## Setup

### 1. Install Dependencies

```bash
cd /app/backend
pip install -r requirements.txt
```

### 2. Configure Supabase

1. Go to your Supabase project dashboard
2. Open the SQL Editor
3. Run the schema from `supabase_schema.sql`

### 3. Start FastAPI Server

The server is automatically started by supervisor:

```bash
sudo supervisorctl restart fastapi
```

### 4. Check logs

```bash
tail -f /var/log/supervisor/fastapi.out.log
tail -f /var/log/supervisor/fastapi.err.log
```

## API Endpoints

### Video Generation

- `POST /api/generate-video` - Start video generation
- `GET /api/videos` - List all videos
- `GET /api/videos/{id}` - Get specific video

### YouTube OAuth

- `GET /auth/google` - Start OAuth flow
- `GET /callback` - OAuth callback
- `POST /api/youtube/upload` - Upload video to YouTube

### Health Check

- `GET /` - Root endpoint
- `GET /health` - Health check

## Architecture

1. **Script Generation**: Gemini 2.0 Flash generates Hindi scripts
2. **Voice Synthesis**: ElevenLabs converts to MP3 (Prem voice)
3. **Visual Generation**: fal.ai Luma Dream Machine creates videos
4. **Video Assembly**: MoviePy assembles final video
5. **YouTube Upload**: Google YouTube Data API v3

## Legal Compliance

- AI-Generated watermark on all videos
- YouTube `is_synthetic` flag set to true
- C2PA metadata (future enhancement)