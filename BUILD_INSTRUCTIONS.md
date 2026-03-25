# Logic Lab — macOS Desktop Build Instructions

## Prerequisites

Before building, ensure you have these installed on your MacBook Air:

```bash
# Node.js 18+ and Yarn
brew install node yarn

# Python 3.11+ with pip
brew install python@3.11

# ffmpeg (for audio-video processing)
brew install ffmpeg
```

## Step 1: Clone & Setup

```bash
# Navigate to your project
cd /path/to/logic-lab

# Install desktop dependencies
cd desktop
yarn install
```

## Step 2: Install Python Backend Dependencies

```bash
# Create a Python virtual environment
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Step 3: Configure Environment

```bash
# Ensure your .env file has all required keys:
# GEMINI_API_KEY=...
# SARVAM_API_KEY=...
# HYPERNATURAL_TOKEN=...
# GOOGLE_CLIENT_ID=...
# GOOGLE_CLIENT_SECRET=...
# GOOGLE_REDIRECT_URI=http://localhost/callback

# Ensure client_secrets.json is in backend/
```

## Step 4: Development Mode

```bash
# Run in development mode (hot reload)
cd desktop
yarn dev
```

This will:
1. Start the Next.js dev server
2. Launch Electron with the FastAPI sidecar
3. Open the Logic Lab desktop window

## Step 5: Build the .dmg

```bash
# Build for macOS (generates .dmg in desktop/dist/)
cd desktop
yarn build:mac
```

The output will be in `desktop/dist/`:
- `Logic Lab-1.0.0-arm64.dmg` (for Apple Silicon MacBook Air)
- `Logic Lab-1.0.0-x64.dmg` (for Intel Macs)

## Step 6: Install

1. Open the `.dmg` file
2. Drag "Logic Lab" to your Applications folder
3. Launch from Applications or Spotlight

## Architecture

```
Logic Lab.app/
├── Contents/
│   ├── MacOS/
│   │   └── Logic Lab          # Electron binary
│   ├── Resources/
│   │   ├── backend/            # Bundled FastAPI backend
│   │   ├── app/                # Bundled Next.js frontend
│   │   └── icon.icns           # App icon
│   └── Info.plist
```

## System Tray

Once running, Logic Lab appears in your macOS Menu Bar:
- **Idle**: "Logic Lab: Idle"
- **Generating**: "Logic Lab: Generating [Video Name]..."
- **Ready**: "Logic Lab: Video Ready for Review"

## Notifications

Native macOS notifications for:
- 🎬 New video ready for review
- ✅ YouTube upload successful
- ⚠️ Credits running low
- ❌ Generation failed

## Troubleshooting

**Backend won't start?**
```bash
# Check Python is accessible
python3 --version

# Check uvicorn is installed
python3 -m pip install uvicorn
```

**FFmpeg not found?**
```bash
brew install ffmpeg
```

**YouTube OAuth not working?**
- Ensure `client_secrets.json` is in the `backend/` directory
- The app will open a browser window for Google authorization
- Token is saved locally — you only need to authorize once
