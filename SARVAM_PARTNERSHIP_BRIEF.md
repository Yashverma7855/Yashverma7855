# 🎬 SoloAgent — AI-Powered Hindi YouTube Shorts Automation Platform
## Partnership Brief for Sarvam AI

---

## Executive Summary

**SoloAgent** is an autonomous content creation platform that converts ANY single-word or phrase input into a complete, high-retention **Hindi/Hinglish YouTube Short** (60 seconds) — fully automated, zero human intervention.

We are building India's first **"Topic → YouTube Short" machine** specifically for the 600M+ Hindi-speaking internet audience. Sarvam AI's Bulbul v3 is the ideal voice engine for this platform due to its unmatched Hindi/Hinglish TTS quality.

---

## How It Works

```
User types: "Samosa" 
     ↓
🧠 AI Script Generator (Gemini 2.5 Flash)
   → Generates 60-sec Hinglish script using "How, When, Where, Why" framework
   → Creates SEO metadata (viral title, description, hashtags)
     ↓
🎙️ Voice Engine (Sarvam AI Bulbul v3 — REQUESTED)
   → Converts Hinglish script to natural Hindi voiceover
   → "Aditya" voice — sharp, clear, energetic
     ↓
🎨 Visual Engine (3-Tier: Google Veo → Imagen → Pexels Stock)
   → Generates 6 cinematic scenes matching script sections
   → 2D animated illustrations + Ken Burns animation
     ↓
🎬 Video Assembler (MoviePy)
   → Composites: visuals + voiceover + scroll-stopper captions + progress bar
   → Exports 1080x1920 MP4 (YouTube Shorts format)
     ↓
📤 Output: Ready-to-upload YouTube Short with SEO package
```

---

## Technical Architecture

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Frontend** | Next.js 14 + Tailwind CSS | Dashboard, Gallery, Real-time tracking |
| **Backend** | FastAPI (Python) | API endpoints, async video pipeline |
| **Script AI** | Google Gemini 2.5 Flash | Hindi/Hinglish script generation |
| **Voice TTS** | **Sarvam AI Bulbul v3** | Hindi voiceover (Aditya voice) |
| **Visuals** | Veo 3.1 + Imagen 4.0 + Pexels | Video/image generation with fallback |
| **Video** | MoviePy + FFmpeg | Assembly, captions, effects |
| **Database** | Supabase (PostgreSQL) | Video metadata, scripts, SEO data |
| **Hosting** | Kubernetes (Cloud) | Scalable deployment |

---

## Why Sarvam AI is Critical for SoloAgent

### 1. Hindi/Hinglish is Our ENTIRE Market
- 600M+ Hindi internet users in India
- YouTube Shorts in Hindi is the fastest-growing content category
- Our scripts use natural Hinglish (code-mixed Hindi + English) — exactly what Bulbul v3 excels at

### 2. Bulbul v3's Unique Advantages for Us
- **Code-mixing excellence**: Our scripts mix Hindi and English naturally ("Bro, ये literally mind-blowing है!")
- **Number/date handling**: Automatic preprocessing of "5000 साल", "₹50,000", "4th Century BC"
- **Natural prosody**: Energetic "Curious Expert" tone requires expressive TTS — Bulbul v3's temperature control is perfect
- **Speed control (pace)**: We use 1.15x pace for high-energy delivery
- **30+ Indian voices**: Ability to offer voice variety to creators

### 3. Scale Potential
- Each video = ~800-1200 characters of TTS
- Target: 100+ videos/day at scale
- ~100,000+ characters/day of Hindi TTS
- Growing to 1M+ characters/day within 6 months

---

## Current Pipeline Performance

| Metric | Value |
|--------|-------|
| Script generation | ~15 seconds |
| Voice generation | ~5 seconds (Sarvam) |
| Visual generation | ~10 seconds (6 scenes) |
| Video assembly | ~3 minutes |
| **Total end-to-end** | **~4 minutes per Short** |
| Video format | 1080x1920, h264, 60 seconds |
| Audio quality | 24kHz MP3, Hinglish |

---

## What We've Built (Live Features)

- **Autonomous Script Generator** — "How, When, Where, Why" framework with "Curious Expert" Hinglish tone
- **3-Tier Visual Engine** — Google Veo → Imagen → Pexels (resilient to quota exhaustion)  
- **3-Tier Voice Engine** — Sarvam AI → ElevenLabs → gTTS (never fails)
- **Scroll-Stopper Captions** — 3-4 word animated captions synced to audio
- **Engagement Progress Bar** — Neon cyan bar showing video progress
- **Ken Burns Animation** — Dynamic zoom/pan on all still images
- **SEO Package** — Auto-generated viral title, description, hashtags
- **Video Gallery** — Watch, download, bulk delete, SEO metadata viewer
- **Download with SEO** — ZIP with video + metadata text file

---

## Partnership Ask

### What We Need from Sarvam AI:
1. **Free API credits** for development and testing (currently at prototype stage)
2. **Startup/builder program access** if available
3. **Priority support** for Hinglish code-mixing optimization
4. **Higher rate limits** for batch video generation

### What Sarvam AI Gets:
1. **Showcase/case study** — Real-world Bulbul v3 deployment for YouTube content creation
2. **Hindi content at scale** — Platform generates pure Hinglish content, demonstrating Sarvam's capabilities
3. **User feedback loop** — Direct feedback on Hinglish TTS quality from content creators
4. **Brand visibility** — "Powered by Sarvam AI" watermark on generated videos
5. **API usage growth** — As platform scales, consistent high-volume API usage

---

## Demo Topics (Try These)

| Input | Output |
|-------|--------|
| "Samosa" | 60-sec Short about Samosa's origin, history, and mind-blowing facts |
| "Bitcoin" | How cryptocurrency works, when it started, why it matters |
| "Diamond" | The 4000-year journey from Indian rivers to modern tech |
| "Sleep" | Why we sleep, what happens in the brain, shocking facts |
| "WiFi" | How wireless internet actually works — simplified |

---

*Built for India's 600M+ Hindi internet users*
*Powered by Sarvam AI Bulbul v3*
