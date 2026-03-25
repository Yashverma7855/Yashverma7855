# Logic Lab (@LogicLabAI) — Product Requirements Document

## Overview
Logic Lab is a desktop-based YouTube automation powerhouse that generates 60-second Hindi YouTube Shorts. It uses AI for scripting, voice generation, cinematic video creation, and audio post-processing.

## Architecture
- **Frontend**: Next.js on port 3000
- **Backend**: FastAPI on port 8001 (auto-started via Next.js instrumentation.js)
- **Database**: Supabase (PostgreSQL)
- **Video Storage**: Local temp directory (/app/backend/temp)

## Core Integrations
| Service | Purpose | Status |
|---------|---------|--------|
| Gemini 2.5 Flash | Script generation (Hindi/Hinglish) | ✅ Working |
| Sarvam AI bulbul:v3 | Hindi voice generation (16 voices) | ✅ Working |
| Hypernatural.ai | Cinematic video generation | ✅ Working |
| ffmpeg | Audio-video merging with auto-ducking | ✅ Working |
| Lo-Fi Music Generator | Background music generation | ✅ Working |

## Video Generation Pipeline
1. **Script**: Gemini generates Hindi/Hinglish script using "Hook → Why → How → Payoff" framework
2. **Voice**: Sarvam AI generates voiceover (selectable: shubh, ritu, etc.)
3. **Video**: Hypernatural.ai creates cinematic documentary-style footage
4. **Audio Swap**: ffmpeg strips Hypernatural audio, replaces with Sarvam voice + auto-ducked Lo-Fi BGM
5. **Output**: 1080x1920 portrait video, ~60s, H.264+AAC, optimized for YouTube Shorts

## API Endpoints
- `GET /health` — Health check
- `GET /api/voices` — List Sarvam AI voices
- `GET /api/hypernatural/status` — Hypernatural connection check
- `POST /api/generate-video` — Trigger full pipeline {topic, voice}
- `GET /api/videos` — List all videos
- `GET /api/videos/{id}` — Get single video
- `DELETE /api/videos/{id}` — Delete video
- `GET /api/video-file/{filename}` — Stream video file
- `POST/GET/PATCH/DELETE /api/series` — Series CRUD
- `GET /api/series/stats` — Series statistics
- `POST /api/series/{id}/generate` — Auto-generate video for series

## Series System
- Master Prompt: Used by Gemini to generate unique, non-repetitive scripts
- Schedule: daily, 3_per_week, weekly, 2_per_day
- Voice Selection: Per-series voice setting

## Completed Features (Phase 1 + Phase 2 + Phase 3)
- [x] FastAPI backend with all endpoints
- [x] Auto-start mechanism (instrumentation.js + start_backend.sh)
- [x] Hypernatural.ai video generation
- [x] Sarvam AI voice generation (bulbul:v3)
- [x] ffmpeg audio swap with numpy-based auto-ducking
- [x] Lo-Fi background music generation
- [x] Series management with master prompts
- [x] Video streaming via API
- [x] **Logic Lab branding** — full Cyber-Lab dark theme, sidebar, header, @LogicLabAI
- [x] **Review Queue** — video preview player, Gemini SEO metadata, metadata editor, approve & upload button
- [x] **YouTube OAuth bridge** — OAuth 2.0 flow, token persistence, upload as Unlisted
- [x] **Series Master Prompt UI** — large text area for defining series personality/persona
- [x] **Video SEO API** — AI-generated Hindi titles, descriptions, and tags
- [x] **Auto-Pilot Scheduler** — APScheduler-based background generator, start/stop/trigger controls
- [x] **Schedule UI Tab** — shows upcoming runs, activity log, engine status, manual trigger
- [x] **macOS Desktop Packaging** — Nextron structure with background.js, sidecar.js, tray.js
- [x] **System Tray Icon** — menu bar status (Idle/Generating/Ready)
- [x] **Native Notifications** — macOS alerts for video ready, upload success, credits low, failures
- [x] **Build Instructions** — complete BUILD_INSTRUCTIONS.md for .dmg generation

## Remaining / Future
- [ ] User should test YouTube OAuth flow on their Mac
- [ ] User should run `yarn build:mac` to generate .dmg
- [ ] Background music library expansion (more Lo-Fi/Ambient tracks)
