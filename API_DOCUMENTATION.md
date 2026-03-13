# 📚 Hindi YouTube Shorts Generator - Complete API Documentation

## Base URL
```
Production: https://hindi-content-studio-1.preview.emergentagent.com
Local:      http://localhost:8001
```

---

## 🔐 Authentication

No authentication required for video generation endpoints.  
YouTube OAuth required only for video upload functionality.

---

## 📹 Video Management Endpoints

### 1. Generate New Video

**Endpoint:** `POST /api/generate-video`

**Description:** Starts the complete video generation pipeline (script → voice → visuals → assembly)

**Request Body:**
```json
{
  "topic": "How precision grinding wheels are manufactured in Uttarakhand India"
}
```

**Response:** `200 OK`
```json
{
  "id": "fe68f922-e240-4669-ba41-f754e85d4401",
  "topic": "How precision grinding wheels are manufactured in Uttarakhand India",
  "status": "processing",
  "message": "Video generation started. Check status at /api/videos/{id}",
  "created_at": "2026-03-09T07:17:19.000732"
}
```

**cURL Example:**
```bash
curl -X POST https://hindi-content-studio-1.preview.emergentagent.com/api/generate-video \
  -H "Content-Type: application/json" \
  -d '{"topic": "Your video topic here"}'
```

**Processing Time:** 6-12 minutes

**Pipeline Steps:**
1. Gemini generates Hindi script (5 sec)
2. ElevenLabs creates voiceover (10 sec)
3. fal.ai generates 6 video clips (5-10 min)
4. MoviePy assembles final video (30 sec)

---

### 2. List All Videos

**Endpoint:** `GET /api/videos`

**Description:** Retrieve all generated videos with their current status

**Query Parameters:**
- None (returns last 100 videos by default)

**Response:** `200 OK`
```json
[
  {
    "id": "fe68f922-e240-4669-ba41-f754e85d4401",
    "topic": "How precision grinding wheels are manufactured",
    "status": "completed",
    "video_url": "/app/backend/temp/fe68f922_final.mp4",
    "youtube_url": "https://www.youtube.com/shorts/ABC123",
    "created_at": "2026-03-09T07:17:19+00:00",
    "updated_at": "2026-03-09T07:25:30+00:00"
  },
  {
    "id": "edcf9e6f-4b0b-4119-855c-8e4886be25c8",
    "topic": "Industrial manufacturing processes",
    "status": "processing",
    "video_url": null,
    "youtube_url": null,
    "created_at": "2026-03-09T07:11:38+00:00",
    "updated_at": "2026-03-09T07:11:39+00:00"
  }
]
```

**Status Values:**
- `processing` - Video is being generated
- `completed` - Video is ready for preview/upload
- `failed` - Generation failed (check error field)
- `draft` - Video saved but not finalized

**cURL Example:**
```bash
curl https://hindi-content-studio-1.preview.emergentagent.com/api/videos
```

---

### 3. Get Specific Video

**Endpoint:** `GET /api/videos/{video_id}`

**Description:** Get details of a specific video by ID

**Path Parameters:**
- `video_id` (UUID) - Video identifier

**Response:** `200 OK`
```json
{
  "id": "fe68f922-e240-4669-ba41-f754e85d4401",
  "topic": "How precision grinding wheels are manufactured",
  "status": "completed",
  "script_hindi": "नमस्कार दोस्तों! क्या आप जानते हैं कि...",
  "video_url": "/app/backend/temp/fe68f922_final.mp4",
  "youtube_url": "https://www.youtube.com/shorts/ABC123",
  "error": null,
  "created_at": "2026-03-09T07:17:19+00:00",
  "updated_at": "2026-03-09T07:25:30+00:00"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Video not found"
}
```

**cURL Example:**
```bash
curl https://hindi-content-studio-1.preview.emergentagent.com/api/videos/fe68f922-e240-4669-ba41-f754e85d4401
```

---

## 🎥 YouTube Integration Endpoints

### 4. Start YouTube OAuth

**Endpoint:** `GET /auth/google`

**Description:** Redirects user to Google OAuth consent screen for YouTube access

**Response:** `302 Redirect`  
Redirects to Google OAuth consent page

**After Authorization:**  
User is redirected to: `/callback?code=OAUTH_CODE&state=STATE`

**cURL Example:**
```bash
# Visit in browser (can't use cURL for OAuth)
https://hindi-content-studio-1.preview.emergentagent.com/auth/google
```

**Required Scopes:**
- `https://www.googleapis.com/auth/youtube.upload`
- `https://www.googleapis.com/auth/youtube`

---

### 5. OAuth Callback Handler

**Endpoint:** `GET /callback`

**Description:** Handles OAuth callback from Google (automatic)

**Query Parameters:**
- `code` (string) - OAuth authorization code
- `state` (string) - State parameter for CSRF protection

**Response:** `302 Redirect`  
Redirects to dashboard with authentication status

**Success:** `/dashboard?auth=success`  
**Failure:** `/dashboard?auth=error&message=ERROR_MESSAGE`

---

### 6. Upload Video to YouTube

**Endpoint:** `POST /api/youtube/upload`

**Description:** Upload a completed video to YouTube as a Short

**Query Parameters:**
- `video_id` (UUID) - ID of video to upload

**Request Body:**
```json
{
  "video_id": "fe68f922-e240-4669-ba41-f754e85d4401"
}
```

**Response:** `200 OK`
```json
{
  "message": "YouTube upload started",
  "video_id": "fe68f922-e240-4669-ba41-f754e85d4401"
}
```

**Error Responses:**

`404 Not Found`
```json
{
  "detail": "Video not found"
}
```

`400 Bad Request`
```json
{
  "detail": "Video must be completed before uploading"
}
```

`401 Unauthorized`
```json
{
  "detail": "No YouTube credentials found. Please authenticate first."
}
```

**cURL Example:**
```bash
curl -X POST "https://hindi-content-studio-1.preview.emergentagent.com/api/youtube/upload?video_id=glassmorphic-creator"
```

**Upload Details:**
- Video uploaded as YouTube Short (vertical format)
- `is_synthetic` flag set to `true`
- Title: "Amazing Facts: {topic}"
- Description: Includes AI-generated disclaimer
- Tags: Hindi, Manufacturing, Industrial, AI Generated, Shorts
- Category: Science & Technology (28)

---

## 🏥 Health & Status Endpoints

### 7. API Information

**Endpoint:** `GET /`

**Description:** Get API version and status

**Response:** `200 OK`
```json
{
  "message": "Hindi YouTube Shorts Generator API",
  "status": "running",
  "version": "1.0.0"
}
```

**cURL Example:**
```bash
curl https://hindi-content-studio-1.preview.emergentagent.com/
```

---

### 8. Health Check

**Endpoint:** `GET /health`

**Description:** Check if API is healthy and responding

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "timestamp": "2026-03-09T07:30:00.123456"
}
```

**cURL Example:**
```bash
curl https://hindi-content-studio-1.preview.emergentagent.com/health
```

---

## 📊 Response Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created successfully |
| 302 | Redirect | OAuth redirect |
| 400 | Bad Request | Invalid request data |
| 404 | Not Found | Resource not found |
| 500 | Server Error | Internal server error |

---

## 🔄 Video Generation Workflow

```
1. POST /api/generate-video
   ↓ (Returns video_id immediately)
   
2. Background Processing Starts:
   - Step 1: Gemini script generation
   - Step 2: ElevenLabs voiceover
   - Step 3: fal.ai video clips (SLOWEST)
   - Step 4: MoviePy assembly
   ↓ (5-12 minutes)
   
3. GET /api/videos/{video_id}
   ↓ (Check status until "completed")
   
4. Preview video locally or via API
   
5. GET /auth/google
   ↓ (Authenticate with YouTube)
   
6. POST /api/youtube/upload
   ↓ (Upload to YouTube Shorts)
   
7. Video live on YouTube!
```

---

## 🧪 Testing Examples

### Generate Video
```bash
# Start generation
VIDEO_ID=$(curl -s -X POST https://hindi-content-studio-1.preview.emergentagent.com/api/generate-video \
  -H "Content-Type: application/json" \
  -d '{"topic": "How steel is manufactured in India"}' \
  | jq -r '.id')

echo "Video ID: $VIDEO_ID"
```

### Check Status
```bash
# Poll status every 30 seconds
while true; do
  STATUS=$(curl -s https://hindi-content-studio-1.preview.emergentagent.com/api/videos/$VIDEO_ID | jq -r '.status')
  echo "Status: $STATUS"
  if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
    break
  fi
  sleep 30
done
```

### List All Videos
```bash
curl -s https://hindi-content-studio-1.preview.emergentagent.com/api/videos | jq '.'
```

---

## ⚠️ Rate Limits & Quotas

### API Limits
- No rate limit on video generation requests
- Background processing queue handles concurrent requests

### External Service Limits
1. **Gemini API**: Check your Google AI Studio quota
2. **ElevenLabs**: Character limit per month (check plan)
3. **fal.ai**: Rate limits apply (check dashboard)
4. **YouTube API**: 10,000 quota units per day (1 upload = 1600 units)

---

## 🐛 Error Handling

### Common Errors

**Gemini Quota Exceeded**
```json
{
  "status": "failed",
  "error": "429 You exceeded your current quota"
}
```
**Solution:** Upgrade Gemini API plan or wait for quota reset

**ElevenLabs Character Limit**
```json
{
  "status": "failed",
  "error": "Character limit exceeded"
}
```
**Solution:** Upgrade ElevenLabs plan

**fal.ai Generation Failed**
```json
{
  "status": "failed",
  "error": "Video generation timeout"
}
```
**Solution:** Retry or check fal.ai service status

**YouTube Upload Failed**
```json
{
  "detail": "No YouTube credentials found"
}
```
**Solution:** Complete OAuth flow at `/auth/google`

---

## 📦 Video File Structure

Generated files are stored in `/app/backend/temp/`:

```
/app/backend/temp/
├── {video_id}_voiceover.mp3          # Hindi voiceover audio
├── {video_id}_clip_0.mp4             # Video clip 1
├── {video_id}_clip_1.mp4             # Video clip 2
├── {video_id}_clip_2.mp4             # Video clip 3
├── {video_id}_clip_3.mp4             # Video clip 4
├── {video_id}_clip_4.mp4             # Video clip 5
├── {video_id}_clip_5.mp4             # Video clip 6
└── {video_id}_final.mp4              # Final assembled video
```

**Final Video Specs:**
- Format: MP4 (H.264)
- Resolution: 1080x1920 (9:16 vertical)
- Frame Rate: 30 FPS
- Audio: AAC, 128kbps
- Duration: ~60 seconds
- Watermark: "AI-Generated / एआई-निर्मित" (top-left corner)

---

## 🔒 Security Notes

1. **API Keys**: All keys stored in environment variables
2. **OAuth Tokens**: Encrypted in Supabase database
3. **Video Files**: Stored locally (consider cleanup policy)
4. **CORS**: Configured for production domain

---

## 📞 Support

**Check Logs:**
```bash
tail -f /var/log/supervisor/fastapi.out.log
tail -f /var/log/supervisor/fastapi.err.log
```

**Restart Service:**
```bash
sudo supervisorctl restart fastapi
```

**Check Service Status:**
```bash
sudo supervisorctl status fastapi
```

---

## 🎉 Quick Start Example

```bash
# 1. Generate video
curl -X POST https://hindi-content-studio-1.preview.emergentagent.com/api/generate-video \
  -H "Content-Type: application/json" \
  -d '{"topic": "How grinding wheels work"}'

# 2. Get video ID from response

# 3. Check status (wait 5-10 minutes)
curl https://hindi-content-studio-1.preview.emergentagent.com/api/videos/{VIDEO_ID}

# 4. When status = "completed", authenticate YouTube
# Visit: https://hindi-content-studio-1.preview.emergentagent.com/auth/google

# 5. Upload to YouTube
curl -X POST "https://hindi-content-studio-1.preview.emergentagent.com/api/youtube/upload?video_id={VIDEO_ID}"

# 6. Check for YouTube URL
curl https://hindi-content-studio-1.preview.emergentagent.com/api/videos/{VIDEO_ID}
```

---

**Last Updated:** March 9, 2026  
**API Version:** 1.0.0  
**Status:** Production Ready ✅
